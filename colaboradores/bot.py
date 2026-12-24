"""Parte do bot do Telegram que atende os colaboradores (aba separada dos posts diários).

Colaboradores (segredo TELEGRAM_COLABORADORES, chat ids separados por vírgula) ou quem estiver
no grupo principal mandam um link, um texto ou um print de notícia. O pedido entra na fila,
o Claude transforma em post (prints são conferidos antes) e o bot entrega a arte + legenda.
Usa o mesmo bot do Telegram dos posts diários; main.py chama as funções daqui.
"""

import json
import os
import re
import time
import uuid

from bot import estado as est
from bot import telegram
from colaboradores import fila


def colaboradores() -> set[str]:
    return {c.strip() for c in os.environ.get("TELEGRAM_COLABORADORES", "").split(",") if c.strip()}


def foto_da_mensagem(msg: dict) -> str | None:
    """file_id da imagem (print) da mensagem, se tiver."""
    if msg.get("photo"):
        return msg["photo"][-1]["file_id"]  # a última é a de maior resolução
    doc = msg.get("document") or {}
    if str(doc.get("mime_type", "")).startswith("image/"):
        return doc["file_id"]
    return None


def receber_pedido(pedidos: list[dict], msg: dict) -> None:
    """Alguém mandou uma notícia (link, texto ou print): guarda na fila para o Claude."""
    chat = str(msg["chat"]["id"])
    texto = (msg.get("text") or msg.get("caption") or "").strip()
    foto = foto_da_mensagem(msg)
    na_conversa_principal = chat in telegram.conversas_da_casa()  # seu privado ou o grupo
    links = re.findall(r"https?://\S+", texto)
    if na_conversa_principal and not links and not foto:
        return  # no grupo, só links e prints viram pedido; o resto é conversa normal
    if not links and not foto and len(texto) < 40:
        telegram.mensagem(
            "Me mande o link da notícia, o texto dela ou um print, que eu preparo a arte e a legenda para postar. 🎬",
            para=chat,
        )
        return
    remetente = msg.get("from", {})
    nome = " ".join(filter(None, [remetente.get("first_name"), remetente.get("last_name")])) or chat
    pedido = {
        "id": uuid.uuid4().hex[:8],
        "chat": chat,
        "nome": nome,
        "texto": texto[:3000],
        "link": links[0] if links else "",
        "criado_em": time.time(),
        "status": "pendente",
    }
    if foto:
        fila.PASTA_PRINTS.mkdir(exist_ok=True)
        destino = fila.PASTA_PRINTS / f"{pedido['id']}.jpg"
        destino.write_bytes(telegram.baixar_arquivo(foto))
        pedido["imagem"] = str(destino.relative_to(est.RAIZ))
    pedidos.append(pedido)
    if foto:
        aviso = ("📥 Print recebido! Antes de virar post, vou conferir se a notícia é verdadeira em fontes "
                 "confiáveis. Te mando aqui o resultado (em até 1 hora, entre 8h e 1h).")
    else:
        aviso = ("📥 Recebido! Vou preparar a arte e a legenda e te mando aqui assim que ficarem prontas "
                 "(em até 1 hora, entre 8h e 1h).")
    telegram.mensagem(aviso, para=chat)
    if not na_conversa_principal:
        tipo = "um print" if foto else "uma notícia"
        telegram.mensagem(f"📥 {nome} mandou {tipo} para virar post:\n{texto[:500]}",
                          para=telegram.grupo_id() or telegram.chat_id())


def _apagar_print(pedido: dict) -> None:
    if pedido.get("imagem"):
        (est.RAIZ / pedido["imagem"]).unlink(missing_ok=True)


def _avisar(pedido: dict, aviso: str) -> None:
    telegram.mensagem(aviso, para=pedido["chat"])
    if pedido["chat"] not in telegram.conversas_da_casa():
        # colaborador no privado: o dono fica sabendo no grupo (ou no privado, se não houver grupo)
        telegram.mensagem(f"{aviso}\n(enviada por {pedido['nome']})", para=telegram.grupo_id() or telegram.chat_id())


def entregar(pedidos: list[dict], r: dict, legenda: str) -> None:
    """O post do pedido ficou pronto: entrega para quem pediu (se não estiver no grupo principal)."""
    pedido = next((p for p in pedidos if p["id"] == r["pedido"]), None)
    chat = (pedido or {}).get("chat") or r.get("colaborador_chat")
    if pedido:
        pedido["status"] = "atendido"
        _apagar_print(pedido)
    if not chat or chat == telegram.destino(r):
        return  # pedido feito na mesma conversa que recebeu o rascunho: já chegou lá
    telegram.enviar_pronto(
        chat, est.imagem_do_rascunho(r), legenda,
        (f"⚠️ {r['aviso']}\n\n" if r.get("aviso") else "")
        + "✅ Post pronto! Segure a imagem para salvar e copie a legenda da próxima mensagem.",
    )


def processar_recusas(pedidos: list[dict]) -> None:
    """O Claude não confirmou a notícia (ou não deu para fazer o post): avisa e encerra o pedido."""
    for arquivo in sorted(fila.PASTA_RECUSAS.glob("*.json")):
        recusa = json.loads(arquivo.read_text(encoding="utf-8"))
        pedido = next((p for p in pedidos if p["id"] == recusa.get("pedido")), None)
        if pedido and pedido["status"] == "pendente":
            pedido["status"] = "recusado"
            _avisar(pedido, f"🔎 Não vou fazer o post desta notícia:\n{pedido['texto'][:300] or '(print)'}\n\n"
                            f"Motivo: {recusa.get('motivo', 'não informado')}")
            _apagar_print(pedido)
        arquivo.unlink()


def expirar(pedidos: list[dict]) -> None:
    limite = time.time() - fila.DIAS_PARA_EXPIRAR * 24 * 3600
    for p in pedidos:
        if p["status"] == "pendente" and p["criado_em"] < limite:
            p["status"] = "expirado"
            _avisar(p, f"😕 Não consegui transformar esta notícia em post:\n{p['texto'][:300] or '(print)'}")
            _apagar_print(p)
