"""Busca as notícias nos feeds RSS das fontes configuradas."""

import calendar
import html
import re
import time
from dataclasses import dataclass

import feedparser
import requests

import config


@dataclass
class Noticia:
    fonte: str
    titulo: str
    link: str
    resumo: str
    conteudo: str
    publicado_em: float  # timestamp


def _limpar_html(texto: str) -> str:
    texto = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", texto or "", flags=re.S | re.I)
    texto = re.sub(r"<[^>]+>", " ", texto)
    texto = html.unescape(texto)
    return re.sub(r"\s+", " ", texto).strip()


def _normalizar_link(link: str) -> str:
    return link.split("?")[0].split("#")[0].rstrip("/")


def buscar(feeds: dict | None = None) -> list[Noticia]:
    feeds = feeds or config.FONTES
    limite = time.time() - config.IDADE_MAXIMA_HORAS * 3600
    noticias: list[Noticia] = []
    for fonte, url in feeds.items():
        try:
            feed = feedparser.parse(url, agent="Mozilla/5.0 (compatible; CinemaNewsBot/1.0)")
        except Exception as erro:  # um feed fora do ar não pode parar tudo
            print(f"[aviso] não consegui ler {fonte}: {erro}")
            continue
        if not feed.entries:
            print(f"[aviso] {fonte} não retornou notícias")
        for item in feed.entries:
            data = item.get("published_parsed") or item.get("updated_parsed")
            quando = calendar.timegm(data) if data else time.time()
            if quando < limite:
                continue
            conteudo = ""
            if item.get("content"):
                conteudo = _limpar_html(item.content[0].get("value", ""))
            noticias.append(
                Noticia(
                    fonte=fonte,
                    titulo=_limpar_html(item.get("title", "")),
                    link=_normalizar_link(item.get("link", "")),
                    resumo=_limpar_html(item.get("summary", ""))[:600],
                    conteudo=conteudo[:8000],
                    publicado_em=quando,
                )
            )
    noticias.sort(key=lambda n: n.publicado_em, reverse=True)
    return noticias


def novas(noticias: list[Noticia], links_usados: list[str]) -> list[Noticia]:
    usados = set(links_usados)
    vistos = set()
    resultado = []
    for n in noticias:
        if n.link and n.link not in usados and n.link not in vistos:
            vistos.add(n.link)
            resultado.append(n)
    return resultado



def texto_completo(link: str) -> str:
    """Abre a matéria e extrai só o texto principal (sem menus e propagandas)."""
    import trafilatura

    try:
        r = requests.get(link, headers={"User-Agent": "Mozilla/5.0 (compatible; CinemaNewsBot/1.0)"}, timeout=30)
        r.raise_for_status()
    except Exception as erro:
        print(f"[aviso] não consegui abrir a matéria: {erro}")
        return ""
    texto = trafilatura.extract(r.text, include_comments=False, include_tables=False) or ""
    return re.sub(r"\s+", " ", texto).strip()[:8000]


def imagens_da_materia(link: str, limite: int = 8) -> list[str]:
    """Links das imagens da matéria: primeiro a imagem principal (og:image), depois as do texto.
    Serve para usar a imagem exata da notícia (pôster, primeira imagem, foto do set)."""
    from urllib.parse import urljoin

    try:
        r = requests.get(link, headers={"User-Agent": "Mozilla/5.0 (compatible; CinemaNewsBot/1.0)"}, timeout=30)
        r.raise_for_status()
    except Exception:
        return []
    pagina = r.text
    achadas = []
    for padrao in (r'<meta[^>]+(?:property|name)=["\'](?:og:image|twitter:image)(?::src)?["\'][^>]*content=["\']([^"\']+)',
                   r'<meta[^>]+content=["\']([^"\']+)["\'][^>]*(?:property|name)=["\'](?:og:image|twitter:image)'):
        achadas += re.findall(padrao, pagina, flags=re.I)
    corpo = pagina[pagina.find("<article"):] if "<article" in pagina else pagina
    for tag in re.findall(r"<img[^>]+>", corpo, flags=re.I):
        srcset = re.search(r'(?:data-)?srcset=["\']([^"\']+)', tag)
        src = re.search(r'(?:data-src|src)=["\']([^"\']+)', tag)
        if srcset:  # pega a maior versão
            achadas.append(srcset.group(1).split(",")[-1].strip().split(" ")[0])
        elif src:
            achadas.append(src.group(1))
    vistas, saida = set(), []
    for u in achadas:
        u = urljoin(link, html.unescape(u.strip()))
        base = u.split("?")[0].lower()
        nome = base.rsplit("/", 1)[-1]
        medidas = [int(v) for v in re.findall(r"[?&](?:w|h|width|height)=(\d+)", u)]
        if not u.startswith("http") or base in vistas or base.endswith((".svg", ".gif")) \
                or "/authors/" in base or any(x in nome for x in ("favicon", "avatar", "sprite", "placeholder")) \
                or (medidas and min(medidas) < 300):  # miniaturas, fotos de autor, ícones
            continue
        vistas.add(base)
        saida.append(u)
    return saida[:limite]
