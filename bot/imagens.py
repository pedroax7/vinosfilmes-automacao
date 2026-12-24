"""Busca imagens para o fundo do card.

- Filmes e séries: TMDB (themoviedb.org) -> imagens de cena (backdrops) e pôsteres.
- Pessoas (atores, diretores): foto principal da Wikipédia, que vem do Wikimedia Commons
  (licença livre, com crédito do autor). Se não houver, tenta a foto do TMDB.

Cada função devolve (imagem, crédito) ou None.

Para não repetir foto no feed, cada imagem tem uma "origem" (ex.: "tmdb:/abc.jpg").
`buscar(..., evitar=[...])` recebe as origens já usadas (da mais recente para a mais
antiga) e escolhe outra imagem do mesmo filme/pessoa. Se todas já foram usadas, pega a
que foi usada há mais tempo. A origem escolhida fica em `ultima_origem`.
"""

import html
import io
import os
import re
import time

import requests
from PIL import Image

AGENTE = {"User-Agent": "VinosFilmesCards/1.0 (cinema news cards)"}
TMDB = "https://api.themoviedb.org/3"
TMDB_IMG = "https://image.tmdb.org/t/p/original"

ultima_origem: str | None = None  # origem da última imagem devolvida por buscar()


def _escolher(candidatas: list[str], evitar: list[str]) -> str | None:
    """Primeira candidata ainda não usada; se todas foram, a usada há mais tempo."""
    if not candidatas:
        return None
    for c in candidatas:
        if c not in evitar:
            return c
    return max(candidatas, key=lambda c: evitar.index(c))


def _get(url: str, **kwargs) -> requests.Response:
    """GET que espera e tenta de novo quando o site pede calma (erro 429)."""
    kwargs.setdefault("headers", AGENTE)
    kwargs.setdefault("timeout", 60)
    for espera in (4, 10, 20, 0):
        r = requests.get(url, **kwargs)
        if r.status_code != 429 or not espera:
            break
        time.sleep(espera)
    r.raise_for_status()
    return r


def _baixar(url: str) -> Image.Image:
    r = _get(url)
    return Image.open(io.BytesIO(r.content)).convert("RGB")


def _tmdb(caminho: str, **params) -> dict:
    cabecalhos = dict(AGENTE)
    token = os.environ.get("TMDB_TOKEN")
    if token:
        cabecalhos["Authorization"] = f"Bearer {token}"
    return _get(f"{TMDB}{caminho}", params=params, headers=cabecalhos, timeout=30).json()


def filme_ou_serie(busca: str, tipo: str = "filme", ano: int | None = None, evitar: list[str] = ()):
    global ultima_origem
    evitar = list(evitar)
    rota = "/search/tv" if tipo == "serie" else "/search/movie"
    params = {"query": busca, "include_adult": "false"}
    if ano:
        params["first_air_date_year" if tipo == "serie" else "year"] = ano
    resultados = _tmdb(rota, **params).get("results", [])
    for item in resultados[:3]:
        # prefere imagens de cena sem texto (idioma "nenhum"); senão, os pôsteres
        imgs = _tmdb(f"/{'tv' if tipo == 'serie' else 'movie'}/{item['id']}/images",
                     include_image_language="null,en,pt")
        backdrops = sorted(imgs.get("backdrops", []), key=lambda b: (b.get("iso_639_1") is not None, -b.get("vote_average", 0)))
        caminhos = [b["file_path"] for b in backdrops]
        if not caminhos:
            posters = sorted(imgs.get("posters", []), key=lambda b: -b.get("vote_average", 0))
            caminhos = [b["file_path"] for b in posters] or ([item["poster_path"]] if item.get("poster_path") else [])
        escolhido = _escolher([f"tmdb:{c}" for c in caminhos], evitar)
        if escolhido:
            ultima_origem = escolhido
            return _baixar(TMDB_IMG + escolhido[5:]), "Imagem: TMDB"
    return None


def _limpar(texto: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", texto or ""))).strip()


def pessoa(nome: str, evitar: list[str] = ()):
    global ultima_origem
    evitar = list(evitar)
    try:
        r = _get(
            "https://en.wikipedia.org/w/api.php",
            params={"action": "query", "titles": nome, "prop": "pageimages", "piprop": "name",
                    "redirects": 1, "format": "json"},
        )
        paginas = r.json().get("query", {}).get("pages", {})
        arquivo = next((p.get("pageimage") for p in paginas.values() if p.get("pageimage")), None)
        if arquivo and f"commons:{arquivo}" in evitar:
            arquivo = None  # essa foto já foi usada: tenta outra no TMDB
            r = _get(
                "https://commons.wikimedia.org/w/api.php",
                params={"action": "query", "titles": f"File:{arquivo}", "prop": "imageinfo",
                        "iiprop": "url|extmetadata", "iiurlwidth": 1600, "format": "json"},
            )
            for p in r.json().get("query", {}).get("pages", {}).values():
                info = (p.get("imageinfo") or [None])[0]
                if not info:
                    continue  # não está no Commons (pode não ser livre): ignora
                meta = info.get("extmetadata", {})
                autor = _limpar(meta.get("Artist", {}).get("value", ""))[:40]
                licenca = _limpar(meta.get("LicenseShortName", {}).get("value", ""))
                credito = "Foto: " + " / ".join(x for x in (autor, licenca, "Wikimedia Commons") if x)
                ultima_origem = f"commons:{arquivo}"
                return _baixar(info.get("thumburl") or info["url"]), credito
    except Exception as erro:
        print(f"[aviso] Wikimedia falhou para {nome}: {erro}")

    # plano B: foto da pessoa no TMDB
    try:
        for item in _tmdb("/search/person", query=nome).get("results", [])[:1]:
            perfis = _tmdb(f"/person/{item['id']}/images").get("profiles", [])
            caminhos = [p["file_path"] for p in sorted(perfis, key=lambda p: -p.get("vote_average", 0))]
            if not caminhos and item.get("profile_path"):
                caminhos = [item["profile_path"]]
            escolhido = _escolher([f"tmdb:{c}" for c in caminhos], evitar)
            if escolhido:
                ultima_origem = escolhido
                return _baixar(TMDB_IMG + escolhido[5:]), "Imagem: TMDB"
    except Exception as erro:
        print(f"[aviso] TMDB falhou para {nome}: {erro}")
    return None


def buscar(pedido: dict | None, evitar: list[str] = ()):
    """pedido = {"tipo": "filme" | "serie" | "pessoa", "busca": "nome original", "ano": 2026 (opcional)}
    evitar = origens de imagens já usadas, da mais recente para a mais antiga."""
    global ultima_origem
    ultima_origem = None
    if not pedido or not pedido.get("busca"):
        return None
    tipo = pedido.get("tipo", "filme")
    try:
        if tipo == "arquivo":  # foto salva no computador (ex.: anexo de um email)
            foto = Image.open(pedido["busca"]).convert("RGB")
            return foto, pedido.get("credito") or None
        if tipo == "url":  # a imagem exata da notícia (pôster, primeira imagem, foto do set)
            ultima_origem = f"url:{pedido['busca']}"
            return _baixar(pedido["busca"]), pedido.get("credito") or "Imagem: Divulgação"
        if tipo == "pessoa":
            return pessoa(pedido["busca"], evitar)
        return filme_ou_serie(pedido["busca"], tipo, pedido.get("ano"), evitar)
    except Exception as erro:
        print(f"[aviso] não achei imagem para {pedido}: {erro}")
        return None
