"""
Programa que o GitHub roda a cada ~15 minutos. Não usa IA. Em cada rodada ele:
  1. manda para o seu Telegram os rascunhos novos que o Claude preparou;
  2. lê as suas respostas (Publicar / Descartar / legenda editada);
  3. publica no Facebook e no Instagram o que você aprovou.

Se as chaves da Meta (META_PAGE_TOKEN etc.) não estiverem configuradas, funciona no
MODO MANUAL: você salva a arte, copia a legenda e posta sozinho. Os botões só servem para
registrar o que foi postado (assim o Claude não repete assuntos).

Comandos no Telegram:
  /start      -> mostra o seu "chat id" (usado na configuração)
  /pendentes  -> reenvia os rascunhos que ainda esperam resposta
Para EDITAR a legenda: use "Responder" na mensagem da legenda e mande o texto novo.

COLABORADORES (segredo TELEGRAM_COLABORADORES no GitHub, chat ids separados por vírgula):
mandam o link de uma notícia para o bot. O pedido entra numa fila, o Claude transforma em
post na próxima rodada dele e o bot devolve a arte + legenda para o colaborador (e manda o
rascunho para você também, com os botões de sempre).
PRINTS: o Claude primeiro confere a notícia em fontes confiáveis. Se não confirmar, cria
rascunhos/recusas/<pedido>.json e o bot avisa o motivo.

GRUPO: se TELEGRAM_CHAT_ID for o id de um grupo (número negativo), tudo acontece nele. Quem
mandar um link ou um print no grupo cria um pedido, e o post pronto chega uma vez só, no próprio grupo.
No grupo, o bot precisa ver as mensagens: no @BotFather, /setprivacy -> Disable.
"""

import json
import os
import re
import time
import traceback
import uuid
from datetime import datetime

from bot import estado as est


DIAS_PARA_EXPIRAR_PEDIDO = 3
PASTA_PRINTS = est.RAIZ / "pedidos"                  # prints recebidos (só o GitHub mexe)
PASTA_RECUSAS = est.PASTA_RASCUNHOS / "recusas"      # pedidos que o Claude não confirmou


def colaboradores() -> set[str]:
    return {c.strip() for c in os.environ.get("TELEGRAM_COLABORADORES", "").split(",") if c.strip()}


def _foto_da_mensagem(msg: dict) -> str | None:
    """file_id da imagem (print) da mensagem, se tiver."""
    if msg.get("photo"):
        return msg["photo"][-1]["file_id"]  # a última é a de maior resolução
    doc = msg.get("document") or {}
    if str(doc.get("mime_type", "")).startswith("image/"):
        return doc["file_id"]
    return None


def receber_pedido(estado: dict, msg: dict) -> None:
    """Alguém mandou uma notícia (link, texto ou print): guarda na fila para o Claude."""
    from bot import telegram

    chat = str(msg["chat"]["id"])
    texto = (msg.get("text") or msg.get("caption") or "").strip()
    foto = _foto_da_mensagem(msg)
    na_conversa_principal = chat == telegram.chat_id()  # seu privado ou o grupo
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
        PASTA_PRINTS.mkdir(exist_ok=True)
        destino = PASTA_PRINTS / f"{pedido['id']}.jpg"
        destino.write_bytes(telegram.baixar_arquivo(foto))
        pedido["imagem"] = str(destino.relative_to(est.RAIZ))
    estado["pedidos"].append(pedido)
    if foto:
        aviso = ("📥 Print recebido! Antes de virar post, vou conferir se a notícia é verdadeira em fontes "
                 "confiáveis. Te mando aqui o resultado (normalmente na próxima rodada da manhã).")
    else:
        aviso = ("📥 Recebido! Vou preparar a arte e a legenda e te mando aqui assim que ficarem prontas "
                 "(normalmente na próxima rodada da manhã).")
    telegram.mensagem(aviso, para=chat)
    if not na_conversa_principal:
        tipo = "um print" if foto else "uma notícia"
        telegram.mensagem(f"📥 {nome} mandou {tipo} para virar post:\n{texto[:500]}")


def _apagar_print(pedido: dict) -> None:
    if pedido.get("imagem"):
        (est.RAIZ / pedido["imagem"]).unlink(missing_ok=True)


def _avisar_sobre_pedido(pedido: dict, aviso: str) -> None:
    from bot import telegram

    if pedido["chat"] != telegram.chat_id():
        telegram.mensagem(aviso, para=pedido["chat"])
    telegram.mensagem(f"{aviso}\n(enviada por {pedido['nome']})")


def processar_recusas(estado: dict) -> None:
    """O Claude não confirmou a notícia (ou não deu para fazer o post): avisa e encerra o pedido."""
    for arquivo in sorted(PASTA_RECUSAS.glob("*.json")):
        recusa = json.loads(arquivo.read_text(encoding="utf-8"))
        pedido = next((p for p in estado["pedidos"] if p["id"] == recusa.get("pedido")), None)
        if pedido and pedido["status"] == "pendente":
            pedido["status"] = "recusado"
            _avisar_sobre_pedido(
                pedido, f"🔎 Não vou fazer o post desta notícia:\n{pedido['texto'][:300] or '(print)'}\n\n"
                        f"Motivo: {recusa.get('motivo', 'não informado')}"
            )
            _apagar_print(pedido)
        arquivo.unlink()


def expirar_pedidos(estado: dict) -> None:
    limite = time.time() - DIAS_PARA_EXPIRAR_PEDIDO * 24 * 3600
    for p in estado["pedidos"]:
        if p["status"] == "pendente" and p["criado_em"] < limite:
            p["status"] = "expirado"
            _avisar_sobre_pedido(p, f"😕 Não consegui transformar esta notícia em post:\n{p['texto'][:300] or '(print)'}")
            _apagar_print(p)


def modo_manual() -> bool:
    return not os.environ.get("META_PAGE_TOKEN")


def enviar_novos(estado: dict, reenviar: bool = False) -> None:
    from bot import telegram

    for r in est.listar_rascunhos():
        id_r = r["id"]
        if id_r in estado["status"]:
            continue
        if id_r in estado["enviados"] and not reenviar:
            continue
        primeira_vez = id_r not in estado["enviados"]
        cabecalho = (
            (f"📥 Enviada por {r['colaborador_nome']}\n" if r.get("colaborador_nome") else "")
            + f"📰 {r['chapeu']} · Fonte: {r['fonte']}\n{r['titulo_original']}\n{r['link']}"
            + (f"\n\nPor que escolhi: {r['motivo']}" if r.get("motivo") else "")
            + (f"\n\n📸 Foto em destaque. Se achar uma foto melhor: {r['sugestao_foto']}"
               if r.get("formato") == "destaque" and r.get("sugestao_foto") else "")
        )
        legenda = estado["legendas_editadas"].get(id_r, r["legenda"])
        estado["enviados"][id_r] = telegram.enviar_rascunho(
            id_r, est.imagem_do_rascunho(r), legenda, cabecalho, manual=modo_manual()
        )
        if r.get("pedido") and primeira_vez:
            entregar_ao_colaborador(estado, r, legenda)


def entregar_ao_colaborador(estado: dict, r: dict, legenda: str) -> None:
    from bot import telegram

    pedido = next((p for p in estado["pedidos"] if p["id"] == r["pedido"]), None)
    chat = (pedido or {}).get("chat") or r.get("colaborador_chat")
    if pedido:
        pedido["status"] = "atendido"
        _apagar_print(pedido)
    if not chat or chat == telegram.chat_id():
        return  # pedido feito no grupo (ou no seu privado): o rascunho já chegou lá
    telegram.enviar_pronto(
        chat, est.imagem_do_rascunho(r), legenda,
        "✅ Post pronto! Segure a imagem para salvar e copie a legenda da próxima mensagem.",
    )


def publicar(estado: dict, rascunho: dict) -> None:
    from bot import meta, telegram

    legenda = estado["legendas_editadas"].get(rascunho["id"], rascunho["legenda"])
    foto_id, _ = meta.publicar_facebook(est.imagem_do_rascunho(rascunho), legenda)
    estado["status"][rascunho["id"]] = "publicado"
    estado["publicados"].append(
        {"titulo": rascunho["titulo_card"], "link": rascunho["link"], "data": datetime.now().isoformat(timespec="minutes")}
    )
    try:
        meta.publicar_instagram(meta.url_da_foto(foto_id), legenda)
        telegram.mensagem(f"✅ Publicado no Facebook e no Instagram!\n{rascunho['titulo_card']}")
    except Exception as erro:
        telegram.mensagem(f"⚠️ Saiu no Facebook, mas o Instagram falhou:\n{erro}")


def processar_telegram(estado: dict) -> None:
    from bot import telegram

    meu_chat = telegram.chat_id()
    rascunhos = {r["id"]: r for r in est.listar_rascunhos()}

    for upd in telegram.buscar_atualizacoes(estado["telegram_offset"]):
        estado["telegram_offset"] = upd["update_id"] + 1

        if "message" in upd:
            msg = upd["message"]
            chat = str(msg["chat"]["id"])
            texto = (msg.get("text") or "").strip()
            if texto.startswith("/start"):
                telegram.mensagem(
                    f"Oi! O seu chat id é: {chat}\n"
                    "Dono da página: coloque esse número no GitHub como TELEGRAM_CHAT_ID.\n"
                    "Colaborador: passe esse número para o dono da página te liberar.",
                    para=chat,
                )
                continue
            if chat in colaboradores() and chat != meu_chat:
                receber_pedido(estado, msg)
                continue
            if chat != meu_chat:
                continue  # ignora qualquer pessoa que não seja você ou um colaborador
            if texto.startswith("/pendentes"):
                enviar_novos(estado, reenviar=True)
            elif msg.get("reply_to_message") and texto:
                alvo = msg["reply_to_message"]["message_id"]
                for id_r, msg_id in estado["enviados"].items():
                    if msg_id == alvo and id_r not in estado["status"]:
                        estado["legendas_editadas"][id_r] = texto
                        telegram.mensagem("✏️ Legenda atualizada. Agora é só tocar em ✅ Publicar na mensagem original.")
                        break
            elif texto or msg.get("caption") or _foto_da_mensagem(msg):
                receber_pedido(estado, msg)
            continue

        if "callback_query" in upd:
            cq = upd["callback_query"]
            if str(cq["message"]["chat"]["id"]) != meu_chat:
                continue
            acao, _, id_r = cq.get("data", "").partition(":")
            rascunho = rascunhos.get(id_r)
            telegram.remover_botoes(cq["message"]["message_id"])
            if not rascunho or id_r in estado["status"]:
                telegram.responder_botao(cq["id"], "Esse rascunho já foi resolvido ou expirou.")
                continue
            if acao == "ok" and modo_manual():
                estado["status"][id_r] = "publicado"
                estado["publicados"].append(
                    {"titulo": rascunho["titulo_card"], "link": rascunho["link"],
                     "data": datetime.now().isoformat(timespec="minutes")}
                )
                telegram.responder_botao(cq["id"], "Anotado como postado 👍")
            elif acao == "ok":
                telegram.responder_botao(cq["id"], "Publicando…")
                try:
                    publicar(estado, rascunho)
                except Exception as erro:
                    estado["status"][id_r] = "erro"
                    telegram.mensagem(f"❌ Não consegui publicar \"{rascunho['titulo_card']}\":\n{erro}")
            elif acao == "nao":
                estado["status"][id_r] = "descartado"
                telegram.responder_botao(cq["id"], "Descartado.")


def rodar() -> None:
    from bot import telegram

    if not os.environ.get("TELEGRAM_BOT_TOKEN"):
        print("TELEGRAM_BOT_TOKEN ainda não configurado: nada a fazer por enquanto.")
        return

    estado = est.carregar()
    try:
        if not telegram.chat_id():
            print("TELEGRAM_CHAT_ID ainda não configurado: só vou responder ao /start.")
            processar_telegram(estado)
            return
        processar_telegram(estado)
        enviar_novos(estado)
        processar_recusas(estado)
        expirar_pedidos(estado)
        est.apagar_velhos()
    except Exception:
        erro = traceback.format_exc()
        print(erro)
        try:
            telegram.mensagem(f"❌ A automação deu erro:\n{erro[-1500:]}")
        except Exception:
            pass
        raise
    finally:
        est.salvar(estado)


if __name__ == "__main__":
    rodar()
