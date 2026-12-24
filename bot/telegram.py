"""Conversa com você pelo Telegram: manda os rascunhos e recebe suas aprovações."""

import json
import os
from pathlib import Path

import requests


def _url(metodo: str) -> str:
    return f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}/{metodo}"


def chat_id() -> str:
    """Seu privado com o bot: recebe os posts diários (e os avisos gerais)."""
    return str(os.environ.get("TELEGRAM_CHAT_ID", "")).strip()


def grupo_id() -> str:
    """Grupo com os colaboradores (opcional): recebe os pedidos e os posts dos colaboradores."""
    return str(os.environ.get("TELEGRAM_GRUPO_ID", "")).strip()


def conversas_da_casa() -> set[str]:
    """Conversas em que o bot obedece: o seu privado e o grupo."""
    return {c for c in (chat_id(), grupo_id()) if c}


def destino(rascunho: dict) -> str:
    """Posts de colaboradores vão para o grupo (se houver); os diários, para o seu privado."""
    return grupo_id() if rascunho.get("pedido") and grupo_id() else chat_id()


def _chamar(metodo: str, **kwargs) -> dict:
    r = requests.post(_url(metodo), timeout=60, **kwargs)
    dados = r.json()
    if not dados.get("ok"):
        raise RuntimeError(f"Telegram {metodo} falhou: {dados}")
    return dados["result"]


def mensagem(texto: str, para: str | None = None) -> None:
    # o Telegram aceita no máximo 4096 caracteres por mensagem
    _chamar("sendMessage", data={"chat_id": para or chat_id(), "text": texto[:4000]})


def enviar_rascunho(id_rascunho: str, imagem: Path, legenda: str, cabecalho: str, manual: bool = False,
                    para: str | None = None) -> int:
    """Manda a imagem e a legenda com os botões. Devolve o id da mensagem da legenda.
    manual=True: você posta sozinho; os botões só registram o que foi usado."""
    sim = "✅ Postei" if manual else "✅ Publicar"
    nao = "🗑️ Não vou usar" if manual else "🗑️ Descartar"
    botoes = {
        "inline_keyboard": [
            [
                {"text": sim, "callback_data": f"ok:{id_rascunho}"},
                {"text": nao, "callback_data": f"nao:{id_rascunho}"},
            ],
        ]
    }
    with open(imagem, "rb") as f:
        _chamar("sendPhoto", data={"chat_id": para or chat_id(), "caption": cabecalho[:1000]}, files={"photo": f})
    # a legenda vai em mensagem separada porque a do Telegram é limitada a 1024 caracteres
    enviada = _chamar(
        "sendMessage",
        data={"chat_id": para or chat_id(), "text": legenda[:4000], "reply_markup": json.dumps(botoes)},
    )
    return enviada["message_id"]


def enviar_pronto(para: str, imagem: Path, legenda: str, cabecalho: str) -> None:
    """Manda a arte e a legenda (sem botões) para um colaborador."""
    with open(imagem, "rb") as f:
        _chamar("sendPhoto", data={"chat_id": para, "caption": cabecalho[:1000]}, files={"photo": f})
    _chamar("sendMessage", data={"chat_id": para, "text": legenda[:4000]})


def baixar_arquivo(file_id: str) -> bytes:
    """Baixa uma foto/arquivo que alguém mandou para o bot."""
    caminho = _chamar("getFile", data={"file_id": file_id})["file_path"]
    r = requests.get(f"https://api.telegram.org/file/bot{os.environ['TELEGRAM_BOT_TOKEN']}/{caminho}", timeout=60)
    r.raise_for_status()
    return r.content


def buscar_atualizacoes(offset: int) -> list[dict]:
    return _chamar("getUpdates", data={"offset": offset, "timeout": 0})


def responder_botao(callback_id: str, texto: str) -> None:
    try:
        _chamar("answerCallbackQuery", data={"callback_query_id": callback_id, "text": texto})
    except RuntimeError:
        pass  # o botão pode ter expirado; não é grave


def remover_botoes(message_id: int, chat: str | None = None) -> None:
    try:
        _chamar(
            "editMessageReplyMarkup",
            data={"chat_id": chat or chat_id(), "message_id": message_id, "reply_markup": json.dumps({"inline_keyboard": []})},
        )
    except RuntimeError:
        pass
