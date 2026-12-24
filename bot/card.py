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


# Região do card onde os rostos devem ficar (acima do título)
ROSTO_CENTRO_Y = 360
ROSTO_ALTURA_MAX = 340
ROSTO_LARGURA_MAX = 880


def _rostos(img: Image.Image) -> list[tuple[int, int, int, int]]:
    """Encontra rostos de frente na foto. Devolve (x, y, largura, altura) na escala original."""
    try:
        import cv2
        import numpy as np
    except ImportError:
        return []
    fator = min(1.0, 900 / max(img.width, img.height))
    pequena = img.convert("L").resize((int(img.width * fator), int(img.height * fator)))
    detector = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    minimo = max(24, int(min(pequena.size) * 0.06))
    achados = detector.detectMultiScale(np.asarray(pequena), scaleFactor=1.1, minNeighbors=6, minSize=(minimo, minimo))
    if len(achados) == 0:
        return []
    maior = max(w for _, _, w, _ in achados)
    # ignora rostinhos bem menores que o principal (fundo, figurantes, falsos positivos)
    return [tuple(int(v / fator) for v in r) for r in achados if r[2] >= maior * 0.45]


def _fundo_desfocado(img: Image.Image) -> Image.Image:
    fundo = _cobrir(img, False).filter(ImageFilter.GaussianBlur(40))
    return Image.blend(fundo, Image.new("RGB", fundo.size, (8, 8, 10)), 0.45)


def _colar(img: Image.Image, escala: float, px: int, py: int) -> Image.Image:
    """Cola a foto redimensionada na posição (px, py); o que sobrar fica com fundo desfocado."""
    foto = img.resize((max(1, int(img.width * escala)), max(1, int(img.height * escala))), Image.LANCZOS)
    if px <= 0 and py <= 0 and foto.width + px >= LARGURA and foto.height + py >= ALTURA:
        return foto.crop((-px, -py, -px + LARGURA, -py + ALTURA))
    base = _fundo_desfocado(img)
    mascara = Image.new("L", foto.size, 255)
    dm = ImageDraw.Draw(mascara)
    borda = 70
    for i in range(borda):  # bordas suaves, para a foto se misturar ao fundo
        v = int(255 * i / borda)
        if px > 0:
            dm.line([(i, 0), (i, foto.height)], fill=v)
        if px + foto.width < LARGURA:
            dm.line([(foto.width - 1 - i, 0), (foto.width - 1 - i, foto.height)], fill=v)
        if py + foto.height < ALTURA:
            dm.line([(0, foto.height - 1 - i), (foto.width, foto.height - 1 - i)], fill=v)
    base.paste(foto, (px, py), mascara)
    return base


def _com_foto(foto: Image.Image, foco_topo: bool, limite_y: int) -> Image.Image:
    """Monta o fundo com a foto. Se houver rostos, garante que fiquem acima de limite_y
    (onde começa o título): primeiro só subindo a foto, depois aproximando um pouco
    e, em último caso, diminuindo a foto."""
    rostos = _rostos(foto)
    if not rostos:
        return _cobrir(foto, foco_topo)

    x0 = min(x for x, _, _, _ in rostos)
    x1 = max(x + w for x, _, w, _ in rostos)
    y0 = min(y for _, y, _, _ in rostos)
    y1 = max(y + h for _, y, _, h in rostos)
    h = y1 - y0
    topo_cabeca, queixo = y0 - 0.3 * h, y1 + 0.12 * h
    centro_x = (x0 + x1) / 2
    W, H = foto.width, foto.height

    def posicao_x(escala: float) -> int:
        largura = W * escala
        if largura <= LARGURA:
            return int((LARGURA - largura) / 2)
        return -int(min(max(centro_x * escala - LARGURA / 2, 0), largura - LARGURA))

    c = max(LARGURA / W, ALTURA / H)  # escala que cobre o card inteiro

    # 1) mesma escala, só ajustando a altura do recorte
    max_desloc = H * c - ALTURA
    padrao = 0 if foco_topo else max_desloc / 3
    padrao = min(padrao, max(0, topo_cabeca * c - 140))  # não corta a cabeça
    necessario = queixo * c - limite_y
    desloc = min(max(padrao, necessario, 0), max_desloc)
    if queixo * c - desloc <= limite_y:
        return _colar(foto, c, posicao_x(c), -int(desloc))

    # 2) aproxima um pouco, com a foto encostada embaixo (o rosto sobe)
    if H - queixo > 0:
        s = (ALTURA - limite_y) / (H - queixo)
        if s <= c * 1.35 and topo_cabeca * s - (H * s - ALTURA) >= 0:
            return _colar(foto, s, posicao_x(s), -int(H * s - ALTURA))

    # 3) diminui a foto, encostada em cima, com fundo desfocado embaixo
    s = max(min(limite_y / max(queixo, 1), c), c * 0.6)
    return _colar(foto, s, posicao_x(s), 0)


def _escurecer(base: Image.Image) -> Image.Image:
    """Escurece de cima para baixo, mais forte embaixo, para o título ficar legível."""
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


def _inteira(foto: Image.Image) -> Image.Image:
    """A imagem inteira, sem cortar nada (pôsteres, artes oficiais), sobre o fundo desfocado."""
    base = _fundo_desfocado(foto)
    escala = min(LARGURA / foto.width, ALTURA / foto.height)
    f = foto.resize((max(1, int(foto.width * escala)), max(1, int(foto.height * escala))), Image.LANCZOS)
    base.paste(f, ((LARGURA - f.width) // 2, (ALTURA - f.height) // 2))
    return base


def gerar_destaque(destino: Path, foto: Image.Image, credito: str | None = None,
                   foco_topo: bool = False, inteira: bool = False) -> Path:
    """Formato "foto em destaque": a foto ocupa o card inteiro, sem título por cima.
    Só a logo pequena no topo, o @ e o crédito da imagem embaixo.
    inteira=True: não corta a imagem (para pôsteres e artes oficiais)."""
    base = _inteira(foto) if inteira else _com_foto(foto, foco_topo, limite_y=ALTURA - 160)

    # sombras suaves só no topo (logo) e na base (@ e crédito)
    sombra = Image.new("L", (LARGURA, ALTURA))
    ds = ImageDraw.Draw(sombra)
    for y in range(230):
        ds.line([(0, y), (LARGURA, y)], fill=int(150 * (1 - y / 230) ** 1.6))
    for y in range(ALTURA - 260, ALTURA):
        t = (y - (ALTURA - 260)) / 260
        ds.line([(0, y), (LARGURA, y)], fill=int(190 * t ** 1.4))
    base = Image.composite(Image.new("RGB", (LARGURA, ALTURA), (8, 8, 10)), base, sombra)

    logo = Image.open(LOGO).convert("RGBA")
    largura_logo = 240
    logo = logo.resize((largura_logo, int(logo.height * largura_logo / logo.width)), Image.LANCZOS)
    base.paste(logo, (60, 55), logo)

    d = ImageDraw.Draw(base)
    f_arroba = _fonte("BebasNeue-Regular.ttf", 38)
    d.text((60, ALTURA - 80), config.ARROBA.upper(), font=f_arroba, fill=_rgb(config.COR_DESTAQUE))
    if credito:
        f_credito = _fonte("BebasNeue-Regular.ttf", 24)
        credito = credito[:90]
        d.text((LARGURA - 60 - d.textlength(credito, font=f_credito), ALTURA - 70), credito,
               font=f_credito, fill=(170, 170, 170))

    destino.parent.mkdir(parents=True, exist_ok=True)
    base.save(destino, "JPEG", quality=92)
    return destino


def gerar(chapeu: str, titulo: str, fonte_noticia: str, destino: Path,
          foto: Image.Image | None = None, credito: str | None = None, foco_topo: bool = False) -> Path:
    destaque = _rgb(config.COR_DESTAQUE)
    texto_cor = _rgb(config.COR_TEXTO)

    # Título: usa a maior fonte que caiba (com foto, ocupa menos espaço para a foto aparecer)
    medidor = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    largura_texto = LARGURA - 2 * MARGEM
    titulo = titulo.upper()
    altura_max, tamanho_max = (520, 120) if foto is not None else (760, 160)
    for tamanho in range(tamanho_max, 50, -4):
        f_titulo = _fonte("Anton-Regular.ttf", tamanho)
        linhas = _quebrar(titulo, f_titulo, largura_texto, medidor)
        altura_linha = int(tamanho * 1.22)
        if len(linhas) <= 6 and altura_linha * len(linhas) <= altura_max:
            break
    rodape_y = ALTURA - 110
    y_titulo = rodape_y - 70 - altura_linha * len(linhas)
    y_chapeu = y_titulo - 90

    if foto is not None:
        base = _escurecer(_com_foto(foto, foco_topo, limite_y=y_chapeu - 30))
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

    # Etiqueta (chapéu)
    f_chapeu = _fonte("BebasNeue-Regular.ttf", 46)
    chapeu = chapeu.upper().strip()[:28]
    w = d.textlength(chapeu, font=f_chapeu)
    d.rectangle([MARGEM, y_chapeu, MARGEM + w + 36, y_chapeu + 58], fill=destaque)
    d.text((MARGEM + 18, y_chapeu + 6), chapeu, font=f_chapeu, fill=(15, 15, 15))

    for i, linha in enumerate(linhas):
        d.text((MARGEM, y_titulo + i * altura_linha), linha, font=f_titulo, fill=texto_cor)

    # Rodapé
    d.line([(MARGEM, rodape_y), (LARGURA - MARGEM, rodape_y)], fill=destaque, width=3)
    f_rodape = _fonte("BebasNeue-Regular.ttf", 40)
    d.text((MARGEM, rodape_y + 22), config.ARROBA.upper(), font=f_rodape, fill=texto_cor)
    fonte_txt = f"FONTE: {fonte_noticia.upper()}" if fonte_noticia else ""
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
