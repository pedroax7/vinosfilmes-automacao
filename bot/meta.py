"""Publica no Facebook e no Instagram pela API oficial da Meta (Graph API)."""

import os
import time
from pathlib import Path

import requests

VERSAO = os.environ.get("META_GRAPH_VERSION", "v24.0")
BASE = f"https://graph.facebook.com/{VERSAO}"


def _token() -> str:
    return os.environ["META_PAGE_TOKEN"]


def _checar(r: requests.Response) -> dict:
    dados = r.json()
    if "error" in dados:
        erro = dados["error"]
        raise RuntimeError(f"Meta: {erro.get('message')} (código {erro.get('code')})")
    return dados


def publicar_facebook(imagem: Path, legenda: str) -> tuple[str, str]:
    """Publica a foto na Página. Devolve (id da foto, id do post)."""
    with open(imagem, "rb") as f:
        r = requests.post(
            f"{BASE}/{os.environ['META_PAGE_ID']}/photos",
            data={"message": legenda, "published": "true", "access_token": _token()},
            files={"source": f},
            timeout=120,
        )
    dados = _checar(r)
    return dados["id"], dados.get("post_id", dados["id"])


def url_da_foto(foto_id: str) -> str:
    """Pega o endereço público da foto que acabou de ir para o Facebook.
    O Instagram precisa de um link público da imagem, e assim não precisamos de hospedagem."""
    r = requests.get(f"{BASE}/{foto_id}", params={"fields": "images", "access_token": _token()}, timeout=60)
    imagens = _checar(r)["images"]
    return max(imagens, key=lambda i: i["width"])["source"]


def publicar_instagram(url_imagem: str, legenda: str) -> str:
    conta = os.environ["META_IG_USER_ID"]
    r = requests.post(
        f"{BASE}/{conta}/media",
        data={"image_url": url_imagem, "caption": legenda, "access_token": _token()},
        timeout=120,
    )
    container = _checar(r)["id"]

    # espera o Instagram processar a imagem
    for _ in range(20):
        r = requests.get(f"{BASE}/{container}", params={"fields": "status_code", "access_token": _token()}, timeout=60)
        status = _checar(r).get("status_code")
        if status == "FINISHED":
            break
        if status in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram recusou a imagem (status {status})")
        time.sleep(3)

    r = requests.post(
        f"{BASE}/{conta}/media_publish",
        data={"creation_id": container, "access_token": _token()},
        timeout=120,
    )
    return _checar(r)["id"]
