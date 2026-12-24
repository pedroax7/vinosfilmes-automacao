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
Para TROCAR A FOTO: use "Responder" no card (foto ou legenda) e mande "outra foto". O pedido
entra na fila dos colaboradores; na rodada seguinte o Claude gera o card com outra imagem e o
card novo substitui o antigo.

COLABORADORES: a parte que atende links e prints mandados por colaboradores fica na aba
colaboradores/ (veja colaboradores/README.md). Este arquivo só chama as funções de lá.
"""

import os
import re
import time
import traceback
import unicodedata
import uuid
from datetime import datetime

from bot import estado as est


def pede_outra_foto(texto: str) -> bool:
    t = unicodedata.normalize("NFKD", texto.lower()).encode("ascii", "ignore").decode()
    return t.startswith("/foto") or bool(
        re.search(r"\b(outra|nova|trocar?|mudar?)\s+(a\s+)?(foto|imagem)\b", t)) and len(t) < 120


def pedir_outra_foto(estado: dict, pedidos: list[dict], alvo: int, meu_chat: str, rascunhos: dict) -> bool:
    """Resposta "outra foto" num card: põe na fila um pedido para o Claude refazer o card."""
    from bot import telegram

    # a foto é enviada logo antes da legenda, então vale responder a qualquer uma das duas
    id_r = next((i for i, m in estado["enviados"].items() if alvo in (m, m - 1) and i not in estado["status"]), None)
    if not id_r or id_r not in rascunhos:
        telegram.mensagem("Não achei esse card (ele já foi resolvido ou expirou).")
        return True
    if any(p.get("tipo") == "trocar_foto" and p.get("rascunho") == id_r and p["status"] == "pendente" for p in pedidos):
        telegram.mensagem("Já pedi outra foto para esse card; logo ele chega. 🔄")
        return True
    pedidos.append({
        "id": uuid.uuid4().hex[:8], "tipo": "trocar_foto", "rascunho": id_r, "chat": meu_chat,
        "nome": "dono da página", "texto": f"Trocar a foto do card: {rascunhos[id_r]['titulo_card']}",
        "link": "", "criado_em": time.time(), "status": "pendente",
    })
    telegram.mensagem("🔄 Combinado! Vou refazer esse card com outra foto e te mando aqui (em até 1 hora, entre 8h e 1h).")
    return True


def modo_manual() -> bool:
    return not os.environ.get("META_PAGE_TOKEN")


def enviar_novos(estado: dict, pedidos: list[dict], reenviar: bool = False) -> None:
    from bot import telegram
    from colaboradores import bot as colab

    for r in est.listar_rascunhos():
        id_r = r["id"]
        if id_r in estado["status"]:
            continue
        if id_r in estado["enviados"] and not reenviar:
            continue
        primeira_vez = id_r not in estado["enviados"]
        cabecalho = (
            (f"⚠️ {r['aviso']}\n\n" if r.get("aviso") else "")
            + (f"📥 Enviada por {r['colaborador_nome']}\n" if r.get("colaborador_nome") else "")
            + f"📰 {r['chapeu']} · Fonte: {r['fonte']}\n{r['titulo_original']}\n{r['link']}"
            + (f"\n\nPor que escolhi: {r['motivo']}" if r.get("motivo") else "")
            + (f"\n\n📸 Foto em destaque. Se achar uma foto melhor: {r['sugestao_foto']}"
               if r.get("formato") == "destaque" and r.get("sugestao_foto") else "")
        )
        antigo = r.get("substitui")
        if antigo and primeira_vez and antigo not in estado["status"]:
            # card refeito com outra foto: o antigo sai de cena e a legenda editada passa para o novo
            if antigo in estado["legendas_editadas"]:
                estado["legendas_editadas"][id_r] = estado["legendas_editadas"][antigo]
            estado["status"][antigo] = "descartado"
            if antigo in estado["enviados"]:
                try:
                    telegram.remover_botoes(estado["enviados"][antigo])
                except Exception:
                    pass
            cabecalho = "🔄 Card refeito com outra foto (substitui o anterior)\n" + cabecalho
        legenda = estado["legendas_editadas"].get(id_r, r["legenda"])
        estado["enviados"][id_r] = telegram.enviar_rascunho(
            id_r, est.imagem_do_rascunho(r), legenda, cabecalho, manual=modo_manual(), para=telegram.destino(r)
        )
        if r.get("pedido") and primeira_vez:
            colab.entregar(pedidos, r, legenda)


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


def processar_telegram(estado: dict, pedidos: list[dict]) -> None:
    from bot import telegram
    from colaboradores import bot as colab

    meu_chat = telegram.chat_id()
    da_casa = telegram.conversas_da_casa()  # seu privado e o grupo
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
                    "Dono da página: no seu privado, esse é o TELEGRAM_CHAT_ID; no grupo, é o TELEGRAM_GRUPO_ID.\n"
                    "Colaborador: passe esse número para o dono da página te liberar.",
                    para=chat,
                )
                continue
            if chat in colab.colaboradores() and chat not in da_casa:
                colab.receber_pedido(pedidos, msg)
                continue
            if chat not in da_casa:
                continue  # ignora qualquer pessoa que não seja você, o grupo ou um colaborador
            if texto.startswith("/pendentes"):
                enviar_novos(estado, pedidos, reenviar=True)
            elif msg.get("reply_to_message") and texto and pede_outra_foto(texto):
                pedir_outra_foto(estado, pedidos, msg["reply_to_message"]["message_id"], meu_chat, rascunhos)
            elif pede_outra_foto(texto):
                telegram.mensagem('Para trocar a foto, use "Responder" na mensagem do card e escreva "outra foto".')
            elif msg.get("reply_to_message") and texto:
                alvo = msg["reply_to_message"]["message_id"]
                for id_r, msg_id in estado["enviados"].items():
                    r = rascunhos.get(id_r)
                    if msg_id == alvo and r and telegram.destino(r) == chat and id_r not in estado["status"]:
                        estado["legendas_editadas"][id_r] = texto
                        telegram.mensagem("✏️ Legenda atualizada. Agora é só tocar no ✅ da mensagem original.", para=chat)
                        break
            elif texto or msg.get("caption") or colab.foto_da_mensagem(msg):
                colab.receber_pedido(pedidos, msg)
            continue

        if "callback_query" in upd:
            cq = upd["callback_query"]
            chat_botao = str(cq["message"]["chat"]["id"])
            if chat_botao not in da_casa:
                continue
            acao, _, id_r = cq.get("data", "").partition(":")
            rascunho = rascunhos.get(id_r)
            telegram.remover_botoes(cq["message"]["message_id"], chat_botao)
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

    from colaboradores import bot as colab, fila

    estado = est.carregar()
    pedidos = fila.carregar() + estado.pop("pedidos", [])  # (pedidos antigos do estado.json migram para a fila)
    try:
        if not telegram.chat_id():
            print("TELEGRAM_CHAT_ID ainda não configurado: só vou responder ao /start.")
            processar_telegram(estado, pedidos)
            return
        processar_telegram(estado, pedidos)
        enviar_novos(estado, pedidos)
        colab.processar_recusas(pedidos)
        colab.expirar(pedidos)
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
        fila.salvar(pedidos)


if __name__ == "__main__":
    rodar()
