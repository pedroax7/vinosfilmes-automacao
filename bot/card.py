"""Gera a imagem do post (1080x1350, formato retrato do Instagram)."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

import config

LARGURA, ALTURA = 1080, 1350
MARGEM = 80
ASSETS = Path(__file__).resolve().parent.parent / "assets"
FONTES = ASSETS / "fonts"
LOGO = ASSETS / "logo_branca.png"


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


def _melhor_x(img: Image.Image) -> int:
    """Escolhe o recorte horizontal com mais detalhes (bordas, rostos, objetos),
    com uma leve preferência pelo centro."""
    from PIL import ImageFilter as F

    pequena = img.convert("L").resize((img.width // 8, img.height // 8))
    bordas = pequena.filter(F.FIND_EDGES)
    largura, altura = bordas.size
    dados = bordas.load()
    colunas = [sum(dados[cx, cy] for cy in range(altura)) for cx in range(largura)]
    janela = LARGURA // 8
    melhor, melhor_x = -1.0, (largura - janela) // 2
    soma = sum(colunas[:janela])
    for x0 in range(0, largura - janela + 1):
        if x0:
            soma += colunas[x0 + janela - 1] - colunas[x0 - 1]
        centro = 1 - abs((x0 + janela / 2) - largura / 2) / largura  # 0.5..1
        nota = soma * (0.7 + 0.3 * centro)
        if nota > melhor:
            melhor, melhor_x = nota, x0
    return min(melhor_x * 8, img.width - LARGURA)


def _cobrir(img: Image.Image, foco_topo: bool) -> Image.Image:
    """Recorta a foto para preencher o card inteiro sem distorcer."""
    escala = max(LARGURA / img.width, ALTURA / img.height)
    img = img.resize((int(img.width * escala) + 1, int(img.height * escala) + 1), Image.LANCZOS)
    x = _melhor_x(img) if img.width - LARGURA > 20 else (img.width - LARGURA) // 2
    y = 0 if foco_topo else (img.height - ALTURA) // 3
    return img.crop((x, y, x + LARGURA, y + ALTURA))


def _com_foto(foto: Image.Image, foco_topo: bool) -> Image.Image:
    base = _cobrir(foto, foco_topo)
    # escurece de cima para baixo, mais forte embaixo, para o título ficar legível
    sombra = Image.new("L", (LARGURA, ALTURA))
    ds = ImageDraw.Draw(sombra)
    for y in range(ALTURA):
        t = y / ALTURA
        if t < 0.18:
            v = 150 - int(t / 0.18 * 90)          # topo escuro (logo)
        elif t < 0.38:
            v = 60
        else:
            v = 60 + int((t - 0.38) / 0.62 * 195)  # base bem escura (título)
        ds.line([(0, y), (LARGURA, y)], fill=min(v, 245))
    preto = Image.new("RGB", (LARGURA, ALTURA), (8, 8, 10))
    return Image.composite(preto, base, sombra)


def gerar(chapeu: str, titulo: str, fonte_noticia: str, destino: Path,
          foto: Image.Image | None = None, credito: str | None = None, foco_topo: bool = False) -> Path:
    destaque = _rgb(config.COR_DESTAQUE)
    texto_cor = _rgb(config.COR_TEXTO)

    if foto is not None:
        base = _com_foto(foto, foco_topo)
    else:
        base = _degrade(_rgb(config.COR_FUNDO_1), _rgb(config.COR_FUNDO_2))
        brilho = Image.new("RGB", (LARGURA, ALTURA), destaque)
        mascara = Image.new("L", (LARGURA, ALTURA), 0)
        ImageDraw.Draw(mascara).ellipse([-300, ALTURA - 500, 700, ALTURA + 400], fill=40)
        base = Image.composite(brilho, base, mascara.filter(ImageFilter.GaussianBlur(160)))

    # logo no topo (versão com o texto branco, para o fundo escuro)
    logo = Image.open(LOGO).convert("RGBA")
    largura_logo = 340
    logo = logo.resize((largura_logo, int(logo.height * largura_logo / logo.width)), Image.LANCZOS)
    base.paste(logo, (MARGEM, 70), logo)

    d = ImageDraw.Draw(base)
    largura_texto = LARGURA - 2 * MARGEM

    # Título: usa a maior fonte que caiba (com foto, ocupa menos espaço para a foto aparecer)
    titulo = titulo.upper()
    altura_max, tamanho_max = (520, 120) if foto is not None else (760, 160)
    for tamanho in range(tamanho_max, 50, -4):
        f_titulo = _fonte("Anton-Regular.ttf", tamanho)
        linhas = _quebrar(titulo, f_titulo, largura_texto, d)
        altura_linha = int(tamanho * 1.22)
        if len(linhas) <= 6 and altura_linha * len(linhas) <= altura_max:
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

    if credito:
        f_credito = _fonte("BebasNeue-Regular.ttf", 24)
        credito = credito[:90]
        d.text(
            (LARGURA - MARGEM - d.textlength(credito, font=f_credito), rodape_y - 36),
            credito,
            font=f_credito,
            fill=(150, 150, 150),
        )

    destino.parent.mkdir(parents=True, exist_ok=True)
    base.save(destino, "JPEG", quality=92)
    return destino
