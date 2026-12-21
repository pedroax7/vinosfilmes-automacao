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
