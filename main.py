"""
Programa principal. O GitHub roda este arquivo a cada ~15 minutos. Em cada rodada ele:
  1. lê suas respostas no Telegram (Publicar / Outra notícia / Descartar / legenda editada);
  2. se chegou um dos horários do config.py, prepara um novo post e te manda para aprovar.

Comandos que você pode mandar para o bot no Telegram:
  /agora   -> prepara um post na hora, fora dos horários
  /start   -> mostra o seu "chat id" (usado na configuração)
Para EDITAR a legenda: responda (arrastar para o lado / "Responder") a mensagem da legenda
com o texto novo. A próxima rodada troca a legenda do rascunho.

Teste local, sem Telegram nem Meta:
  python main.py --teste
"""

import sys
import time
import traceback
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import config
from bot import card, estado as est, noticias, redator

PASTA_RASCUNHOS = Path(__file__).resolve().parent / "rascunhos"


# ------------------------------------------------------------------
# Criar rascunho
# ------------------------------------------------------------------
def criar_rascunho(estado: dict, horario: str = "manual") -> dict | None:
    from bot import telegram

    todas = noticias.buscar()
    candidatas = noticias.novas(todas, estado["links_usados"])[:40]
    if not candidatas:
        telegram.mensagem("Não encontrei notícias novas agora. Tento de novo no próximo horário.")
        return None

    ultimos = [p["titulo"] for p in estado["publicados"][-15:]]
    pendentes = [r["titulo_original"] for r in estado["rascunhos"].values() if r["status"] == "pendente"]
    noticia, motivo = redator.escolher(candidatas, ultimos + pendentes)
    post = redator.escrever(noticia)
    legenda = redator.montar_legenda(post)

    id_r = uuid.uuid4().hex[:8]
    imagem = card.gerar(post.chapeu, post.titulo_card, noticia.fonte, PASTA_RASCUNHOS / f"{id_r}.jpg", post.obra)

    cabecalho = (
        f"📰 Rascunho {id_r} ({horario})\n"
        f"Fonte: {noticia.fonte}\n{noticia.titulo}\n{noticia.link}\n\n"
        f"Por que escolhi: {motivo}"
    )
    msg_id = telegram.enviar_rascunho(id_r, imagem, legenda, cabecalho)

    rascunho = {
        "id": id_r,
        "status": "pendente",
        "criado_em": time.time(),
        "horario": horario,
        "fonte": noticia.fonte,
        "link": noticia.link,
        "titulo_original": noticia.titulo,
        "titulo": post.titulo_card,
        "legenda": legenda,
        "imagem": str(imagem.relative_to(Path(__file__).resolve().parent)),
        "msg_legenda_id": msg_id,
    }
    estado["rascunhos"][id_r] = rascunho
    estado["links_usados"].append(noticia.link)
    return rascunho


# ------------------------------------------------------------------
# Publicar
# ------------------------------------------------------------------
def publicar(estado: dict, rascunho: dict) -> None:
    from bot import meta, telegram

    imagem = Path(__file__).resolve().parent / rascunho["imagem"]
    foto_id, post_fb = meta.publicar_facebook(imagem, rascunho["legenda"])
    rascunho["facebook_post"] = post_fb
    try:
        url = meta.url_da_foto(foto_id)
        post_ig = meta.publicar_instagram(url, rascunho["legenda"])
        rascunho["instagram_post"] = post_ig
        telegram.mensagem(f"✅ Publicado no Facebook e no Instagram!\n{rascunho['titulo']}")
    except Exception as erro:
        telegram.mensagem(f"⚠️ Saiu no Facebook, mas o Instagram falhou:\n{erro}")
    rascunho["status"] = "publicado"
    estado["publicados"].append(
        {"titulo": rascunho["titulo"], "link": rascunho["link"], "data": datetime.now().isoformat(timespec="minutes")}
    )


# ------------------------------------------------------------------
# Ler o Telegram
# ------------------------------------------------------------------
def processar_telegram(estado: dict) -> bool:
    """Devolve True se você pediu /agora."""
    from bot import telegram

    pediu_agora = False
    meu_chat = telegram.chat_id()
    atualizacoes = telegram.buscar_atualizacoes(estado["telegram_offset"])

    for upd in atualizacoes:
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
            if texto.startswith("/agora"):
                pediu_agora = True
            elif msg.get("reply_to_message") and texto:
                alvo = msg["reply_to_message"]["message_id"]
                for r in estado["rascunhos"].values():
                    if r.get("msg_legenda_id") == alvo and r["status"] == "pendente":
                        r["legenda"] = texto
                        telegram.mensagem(f"✏️ Legenda do rascunho {r['id']} atualizada. Agora é só tocar em ✅ Publicar na mensagem original.")
                        break
            continue

        if "callback_query" in upd:
            cq = upd["callback_query"]
            if str(cq["message"]["chat"]["id"]) != meu_chat:
                continue
            acao, _, id_r = cq.get("data", "").partition(":")
            rascunho = estado["rascunhos"].get(id_r)
            telegram.remover_botoes(cq["message"]["message_id"])
            if not rascunho or rascunho["status"] != "pendente":
                telegram.responder_botao(cq["id"], "Esse rascunho já foi resolvido.")
                continue

            if acao == "ok":
                telegram.responder_botao(cq["id"], "Publicando…")
                try:
                    publicar(estado, rascunho)
                except Exception as erro:
                    rascunho["status"] = "erro"
                    telegram.mensagem(f"❌ Não consegui publicar o rascunho {id_r}:\n{erro}")
            elif acao == "outra":
                rascunho["status"] = "trocado"
                telegram.responder_botao(cq["id"], "Buscando outra notícia…")
                criar_rascunho(estado, rascunho["horario"])
            elif acao == "nao":
                rascunho["status"] = "descartado"
                telegram.responder_botao(cq["id"], "Descartado.")
    return pediu_agora


# ------------------------------------------------------------------
# Horários
# ------------------------------------------------------------------
def horario_pendente(estado: dict) -> str | None:
    agora = datetime.now(ZoneInfo(config.FUSO))
    hoje = agora.strftime("%Y-%m-%d")
    feitos = estado["horarios_feitos"].setdefault(hoje, [])
    vencidos = []
    for h in config.HORARIOS:
        hora, minuto = map(int, h.split(":"))
        momento = agora.replace(hour=hora, minute=minuto, second=0, microsecond=0)
        if momento <= agora < momento + timedelta(hours=2) and h not in feitos:
            vencidos.append(h)
    if not vencidos:
        return None
    feitos.extend(vencidos)  # se perdeu algum horário, não manda vários de uma vez
    return vencidos[-1]


def limpar_rascunhos_velhos(estado: dict) -> None:
    limite = time.time() - 3 * 24 * 3600
    for id_r in list(estado["rascunhos"]):
        r = estado["rascunhos"][id_r]
        if r["criado_em"] < limite:
            caminho = Path(__file__).resolve().parent / r["imagem"]
            caminho.unlink(missing_ok=True)
            del estado["rascunhos"][id_r]


# ------------------------------------------------------------------
def rodar() -> None:
    from bot import telegram

    estado = est.carregar()
    try:
        if not telegram.chat_id():
            print("TELEGRAM_CHAT_ID ainda não configurado: só vou responder ao /start.")
            processar_telegram(estado)
            return
        pediu_agora = processar_telegram(estado)
        horario = horario_pendente(estado)
        if horario or pediu_agora:
            criar_rascunho(estado, horario or "manual")
        limpar_rascunhos_velhos(estado)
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


def teste_local() -> None:
    """Gera um post de exemplo no seu computador, sem mandar nada para lugar nenhum."""
    todas = noticias.buscar()
    print(f"{len(todas)} notícias encontradas nas últimas {config.IDADE_MAXIMA_HORAS}h")
    if not todas:
        return
    noticia, motivo = redator.escolher(todas[:40], [])
    print(f"\nEscolhida: [{noticia.fonte}] {noticia.titulo}\nMotivo: {motivo}\n")
    post = redator.escrever(noticia)
    destino = card.gerar(post.chapeu, post.titulo_card, noticia.fonte, PASTA_RASCUNHOS / "teste.jpg", post.obra)
    print(redator.montar_legenda(post))
    print(f"\nImagem salva em: {destino}")


if __name__ == "__main__":
    if "--teste" in sys.argv:
        teste_local()
    else:
        rodar()
