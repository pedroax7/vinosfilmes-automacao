"""Publica notícias no site (WordPress) pela API REST.

A senha de aplicativo não fica no código: o ambiente do Claude a injeta nas requisições
para o site. Fora desse ambiente, defina WP_USUARIO e WP_SENHA_APP.
"""

import io
import os
import re
import unicodedata

import requests
from PIL import Image

SITE = "https://www.vinosfilmes.com.br/wp-json/wp/v2"
CATEGORIA_NOTICIAS = 120
AGENTE = {"User-Agent": "VinosFilmesAutomacao/1.0"}


def _auth():
    usuario, senha = os.environ.get("WP_USUARIO"), os.environ.get("WP_SENHA_APP")
    return (usuario, senha) if usuario and senha else None


def _req(metodo: str, caminho: str, **kwargs) -> dict:
    kwargs.setdefault("timeout", 120)
    cab = dict(AGENTE) | kwargs.pop("headers", {})
    r = requests.request(metodo, f"{SITE}{caminho}", headers=cab, auth=_auth(), **kwargs)
    if r.status_code >= 400:
        raise RuntimeError(f"WordPress respondeu {r.status_code}: {r.text[:400]}")
    return r.json()


def quem_sou() -> dict:
    return _req("GET", "/users/me", params={"context": "edit", "_fields": "name,roles"})


def _nome_arquivo(titulo: str) -> str:
    s = unicodedata.normalize("NFKD", titulo).encode("ascii", "ignore").decode()
    s = re.sub(r"[^a-zA-Z0-9]+", "-", s).strip("-").lower()
    return (s[:60] or "imagem") + ".jpg"


def enviar_imagem(foto: Image.Image, titulo: str, credito: str | None = None) -> int:
    """Sobe a foto (JPEG, até 1920 px de largura) na biblioteca de mídia e devolve o id."""
    foto = foto.convert("RGB")
    if foto.width > 1920:
        foto = foto.resize((1920, round(foto.height * 1920 / foto.width)), Image.LANCZOS)
    buf = io.BytesIO()
    foto.save(buf, "JPEG", quality=88, optimize=True)
    midia = _req(
        "POST", "/media", data=buf.getvalue(),
        headers={"Content-Type": "image/jpeg",
                 "Content-Disposition": f'attachment; filename="{_nome_arquivo(titulo)}"'},
    )
    dados = {"alt_text": titulo, "title": titulo}
    if credito:
        dados["caption"] = credito
    _req("POST", f"/media/{midia['id']}", json=dados)
    return midia["id"]


# categorias extras que o Claude pode usar além de Notícias (nome -> id no WordPress)
CATEGORIAS_EXTRAS = {"cinema": 118, "series": 459}


def criar_post(titulo: str, conteudo_html: str, imagem_id: int | None = None,
               status: str = "publish", resumo: str = "", extras: list[str] | None = None) -> dict:
    categorias = [CATEGORIA_NOTICIAS] + [CATEGORIAS_EXTRAS[c] for c in (extras or []) if c in CATEGORIAS_EXTRAS]
    dados = {"title": titulo, "content": conteudo_html, "status": status,
             "categories": categorias, "excerpt": resumo}
    if imagem_id:
        dados["featured_media"] = imagem_id
    return _req("POST", "/posts", json=dados)


def ja_existe(titulo: str) -> str | None:
    """Link de um post recente com o mesmo título, para não publicar duas vezes."""
    for p in _req("GET", "/posts", params={"search": titulo[:60], "per_page": 5, "status": "publish,draft,future",
                                           "context": "edit", "_fields": "title,link"}):
        if p["title"]["raw"].strip().lower() == titulo.strip().lower():
            return p["link"]
    return None
