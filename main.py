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
"""

import os
import traceback
from datetime import datetime

from bot import estado as est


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
        cabecalho = (
            f"📰 {r['chapeu']} · Fonte: {r['fonte']}\n{r['titulo_original']}\n{r['link']}"
            + (f"\n\nPor que escolhi: {r['motivo']}" if r.get("motivo") else "")
            + (f"\n\n📸 Foto em destaque. Se achar uma foto melhor: {r['sugestao_foto']}"
               if r.get("formato") == "destaque" and r.get("sugestao_foto") else "")
        )
        legenda = estado["legendas_editadas"].get(id_r, r["legenda"])
        estado["enviados"][id_r] = telegram.enviar_rascunho(
            id_r, est.imagem_do_rascunho(r), legenda, cabecalho, manual=modo_manual()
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
                telegram.mensagem(f"Oi! O seu chat id é: {chat}\nColoque esse número no GitHub como TELEGRAM_CHAT_ID.", para=chat)
                continue
            if chat != meu_chat:
                continue  # ignora qualquer pessoa que não seja você
            if texto.startswith("/pendentes"):
                enviar_novos(estado, reenviar=True)
            elif msg.get("reply_to_message") and texto:
                alvo = msg["reply_to_message"]["message_id"]
                for id_r, msg_id in estado["enviados"].items():
                    if msg_id == alvo and id_r not in estado["status"]:
                        estado["legendas_editadas"][id_r] = texto
                        telegram.mensagem("✏️ Legenda atualizada. Agora é só tocar em ✅ Publicar na mensagem original.")
                        break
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
