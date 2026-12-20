"""Gera a imagem do post (1080x1350, formato retrato do Instagram)."""

import io
import os
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import config

LARGURA, ALTURA = 1080, 1350
MARGEM = 80
FONTES = Path(__file__).resolve().parent.parent / "assets" / "fonts"


def _fonte(nome: str, tamanho: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTES / nome), tamanho)


def _rgb(hexa: str) -> tuple[int, int, int]:
    hexa = hexa.lstrip("#")
    return tuple(int(hexa[i : i + 2], 16) for i in (0, 2, 4))


def _degrade(c1, c2) -> Image.Image:
    img = Image.new("RGB", (LARGURA, ALTURA))
    d = ImageDraw.Draw(img)
    for y in range(ALTURA):
        t = y / ALTURA
        cor = tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))
        d.line([(0, y), (LARGURA, y)], fill=cor)
    return img


def _imagem_tmdb(obra: str | None) -> Image.Image | None:
    """Se você configurar TMDB_API_KEY, usa uma imagem oficial do filme como fundo."""
    chave = os.environ.get("TMDB_API_KEY")
    if not chave or not obra:
        return None
    try:
        r = requests.get(
            "https://api.themoviedb.org/3/search/multi",
            params={"api_key": chave, "query": obra, "language": "pt-BR"},
            timeout=20,
        )
        r.raise_for_status()
        for item in r.json().get("results", []):
            caminho = item.get("backdrop_path") or item.get("poster_path")
            if item.get("media_type") in ("movie", "tv") and caminho:
                img = requests.get(f"https://image.tmdb.org/t/p/original{caminho}", timeout=30)
                img.raise_for_status()
                return Image.open(io.BytesIO(img.content)).convert("RGB")
    except Exception as erro:
        print(f"[aviso] TMDB falhou: {erro}")
    return None


def _cobrir(img: Image.Image) -> Image.Image:
    """Recorta a imagem para preencher o card inteiro sem distorcer."""
    escala = max(LARGURA / img.width, ALTURA / img.height)
    img = img.resize((int(img.width * escala) + 1, int(img.height * escala) + 1), Image.LANCZOS)
    x = (img.width - LARGURA) // 2
    y = (img.height - ALTURA) // 3
    return img.crop((x, y, x + LARGURA, y + ALTURA))


def _quebrar(texto: str, fonte, largura_max: int, draw) -> list[str]:
    linhas, atual = [], ""
    for palavra in texto.split():
        teste = f"{atual} {palavra}".strip()
        if draw.textlength(teste, font=fonte) <= largura_max:
            atual = teste
        else:
            if atual:
                linhas.append(atual)
            atual = palavra
    if atual:
        linhas.append(atual)
    return linhas


def gerar(chapeu: str, titulo: str, fonte_noticia: str, destino: Path, obra: str | None = None) -> Path:
    destaque = _rgb(config.COR_DESTAQUE)
    texto_cor = _rgb(config.COR_TEXTO)

    foto = _imagem_tmdb(obra)
    if foto:
        base = _cobrir(foto)
        # escurece a parte de baixo para o texto ficar legível
        sombra = Image.new("L", (LARGURA, ALTURA))
        ds = ImageDraw.Draw(sombra)
        for y in range(ALTURA):
            t = max(0.0, (y - ALTURA * 0.25) / (ALTURA * 0.75))
            ds.line([(0, y), (LARGURA, y)], fill=int(60 + 190 * t))
        preto = Image.new("RGB", (LARGURA, ALTURA), (0, 0, 0))
        base = Image.composite(preto, base, sombra)
    else:
        base = _degrade(_rgb(config.COR_FUNDO_1), _rgb(config.COR_FUNDO_2))
        # detalhe decorativo: faixa de "película" no topo
        d = ImageDraw.Draw(base)
        for x in range(MARGEM, LARGURA - MARGEM - 20, 56):
            d.rounded_rectangle([x, 70, x + 30, 92], radius=5, fill=(40, 40, 52))
        brilho = Image.new("RGB", (LARGURA, ALTURA), destaque)
        mascara = Image.new("L", (LARGURA, ALTURA), 0)
        ImageDraw.Draw(mascara).ellipse([-300, ALTURA - 500, 700, ALTURA + 400], fill=40)
        base = Image.composite(brilho, base, mascara.filter(ImageFilter.GaussianBlur(160)))

    d = ImageDraw.Draw(base)
    largura_texto = LARGURA - 2 * MARGEM

    # Título: usa a maior fonte que caiba em até 6 linhas e ~760px de altura
    titulo = titulo.upper()
    for tamanho in range(160, 50, -4):
        f_titulo = _fonte("Anton-Regular.ttf", tamanho)
        linhas = _quebrar(titulo, f_titulo, largura_texto, d)
        altura_linha = int(tamanho * 1.22)
        if len(linhas) <= 6 and altura_linha * len(linhas) <= 760:
            break

    rodape_y = ALTURA - 110
    bloco_altura = altura_linha * len(linhas)
    y_titulo = rodape_y - 70 - bloco_altura

    # Etiqueta (chapéu)
    f_chapeu = _fonte("BebasNeue-Regular.ttf", 46)
    chapeu = chapeu.upper().strip()[:28]
    w = d.textlength(chapeu, font=f_chapeu)
    y_chapeu = y_titulo - 90
    d.rectangle([MARGEM, y_chapeu, MARGEM + w + 36, y_chapeu + 58], fill=destaque)
    d.text((MARGEM + 18, y_chapeu + 6), chapeu, font=f_chapeu, fill=(15, 15, 15))

    for i, linha in enumerate(linhas):
        d.text((MARGEM, y_titulo + i * altura_linha), linha, font=f_titulo, fill=texto_cor)

    # Rodapé
    d.line([(MARGEM, rodape_y), (LARGURA - MARGEM, rodape_y)], fill=destaque, width=3)
    f_rodape = _fonte("BebasNeue-Regular.ttf", 40)
    d.text((MARGEM, rodape_y + 22), config.ARROBA.upper(), font=f_rodape, fill=texto_cor)
    fonte_txt = f"FONTE: {fonte_noticia.upper()}"
    d.text(
        (LARGURA - MARGEM - d.textlength(fonte_txt, font=f_rodape), rodape_y + 22),
        fonte_txt,
        font=f_rodape,
        fill=(190, 190, 190),
    )

    destino.parent.mkdir(parents=True, exist_ok=True)
    base.save(destino, "JPEG", quality=92)
    return destino
