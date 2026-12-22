"""
Ferramentas que o Claude usa para postar releases da pasta SITE do Outlook no site.
(Instruções completas em INSTRUCOES_SITE.md.)

  python postar_site.py postados                      -> lista os emails que já viraram post
  python postar_site.py imagem filme "Paper Tiger" 2026   -> testa a capa (salva teste_capa.jpg)
  python postar_site.py imagem arquivo /caminho/foto.jpg  -> (tipos: filme, serie, pessoa, arquivo, url)
  python postar_site.py postar post.json              -> publica e registra o email como postado
  python postar_site.py fora_listados                 -> emails da pasta Fora de Pauta já respondidos
  python postar_site.py fora_registrar "<email_id>" "Assunto"  -> marca um email como respondido
  python postar_site.py eventos_listados              -> emails da pasta Eventos já respondidos
  python postar_site.py eventos_registrar "<email_id>" "Assunto"
  python postar_site.py publicidade_registrar site|redes "<email_id>" "Título"  -> livro só publicitário: marca como tratado sem publicar
"""

import io
import json
import sys
from datetime import datetime
from pathlib import Path

import requests
from PIL import Image

from bot import imagens, wordpress

REGISTRO = Path(__file__).resolve().parent / "site_postados.json"
FORA = Path(__file__).resolve().parent / "fora_de_pauta.json"
EVENTOS = Path(__file__).resolve().parent / "eventos_respondidos.json"


def _registro() -> list[dict]:
    return json.loads(REGISTRO.read_text(encoding="utf-8")) if REGISTRO.exists() else []


def capa(pedido: dict | None):
    """Devolve (imagem, crédito) ou None. Aceita também {"tipo": "url", "busca": "https://..."}."""
    if pedido and pedido.get("tipo") == "url":
        try:
            r = requests.get(pedido["busca"], timeout=60, headers=imagens.AGENTE)
            r.raise_for_status()
            return Image.open(io.BytesIO(r.content)).convert("RGB"), pedido.get("credito") or "Imagem: Divulgação"
        except Exception as erro:
            print(f"[aviso] não consegui baixar {pedido['busca']}: {erro}")
            return None
    resultado = imagens.buscar(pedido)
    if resultado and pedido.get("tipo") == "arquivo" and not resultado[1]:
        resultado = (resultado[0], "Imagem: Divulgação")
    return resultado


def cmd_postados() -> None:
    for p in _registro()[-40:]:
        print(f"- {p['email_id']} | {p['data']} | {p['titulo']}")


def cmd_imagem(args: list[str]) -> None:
    pedido = {"tipo": args[0], "busca": args[1]}
    if len(args) > 2:
        pedido["ano"] = int(args[2])
    resultado = capa(pedido)
    if not resultado:
        sys.exit("Nenhuma imagem encontrada.")
    resultado[0].save("teste_capa.jpg", quality=85)
    print(f"Salvo em teste_capa.jpg ({resultado[0].width}x{resultado[0].height}) · {resultado[1]}")


def cmd_postar(arquivo: str) -> None:
    post = json.loads(Path(arquivo).read_text(encoding="utf-8"))
    invalidas = set(post.get("categorias") or []) - set(wordpress.CATEGORIAS_EXTRAS)
    if invalidas:
        sys.exit(f"Categorias desconhecidas: {invalidas}. Use: {list(wordpress.CATEGORIAS_EXTRAS)}")
    for campo in ("email_id", "titulo", "conteudo"):
        if not post.get(campo):
            sys.exit(f"Falta o campo '{campo}'")
    if any(p["email_id"] == post["email_id"] for p in _registro()):
        sys.exit("Esse email já foi postado (veja site_postados.json).")
    existente = wordpress.ja_existe(post["titulo"])
    if existente:
        sys.exit(f"Já existe um post com esse título: {existente}")

    imagem_id = None
    for pedido in post.get("imagens") or []:  # tenta na ordem até achar uma
        resultado = capa(pedido)
        if resultado:
            imagem_id = wordpress.enviar_imagem(resultado[0], post["titulo"], resultado[1])
            break
    if not imagem_id:
        print("[aviso] post sem imagem de capa")

    criado = wordpress.criar_post(post["titulo"], post["conteudo"], imagem_id,
                                  post.get("status", "publish"), post.get("resumo", ""),
                                  post.get("categorias"))
    registro = _registro()
    registro.append({"email_id": post["email_id"], "titulo": post["titulo"], "link": criado["link"],
                     "post_id": criado["id"], "data": datetime.now().isoformat(timespec="minutes")})
    REGISTRO.write_text(json.dumps(registro, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{criado['status'].upper()}: {criado['link']}")


def cmd_fora(args: list[str], arquivo: Path = FORA) -> None:
    lista = json.loads(arquivo.read_text(encoding="utf-8")) if arquivo.exists() else []
    if not args:
        for e in lista[-60:]:
            print(f"- {e['email_id']} | {e['data']} | {e['assunto']}")
        return
    if any(e["email_id"] == args[0] for e in lista):
        sys.exit("Esse email já está registrado.")
    lista.append({"email_id": args[0], "assunto": args[1] if len(args) > 1 else "",
                  "data": datetime.now().isoformat(timespec="minutes")})
    arquivo.write_text(json.dumps(lista, ensure_ascii=False, indent=1), encoding="utf-8")
    print("Registrado.")


def cmd_publicidade(args: list[str]) -> None:
    """Registra um email tratado como só publicitário (ex.: livro de autor brasileiro), sem publicar."""
    if len(args) < 2 or args[0] not in ("site", "redes"):
        sys.exit('Uso: python postar_site.py publicidade_registrar site|redes "<email_id>" "Título"')
    arquivo = REGISTRO if args[0] == "site" else Path(__file__).resolve().parent / "redes_postados.json"
    lista = json.loads(arquivo.read_text(encoding="utf-8")) if arquivo.exists() else []
    if any(e["email_id"] == args[1] for e in lista):
        sys.exit("Esse email já está registrado.")
    lista.append({"email_id": args[1], "titulo": "[publicidade] " + (args[2] if len(args) > 2 else ""),
                  "link": "", "data": datetime.now().isoformat(timespec="minutes")})
    arquivo.write_text(json.dumps(lista, ensure_ascii=False, indent=1), encoding="utf-8")
    print("Registrado como só publicitário (não publicado).")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "postados":
        cmd_postados()
    elif cmd == "imagem" and len(args) >= 2:
        cmd_imagem(args)
    elif cmd == "fora_listados":
        cmd_fora([])
    elif cmd == "fora_registrar" and args:
        cmd_fora(args)
    elif cmd == "eventos_listados":
        cmd_fora([], EVENTOS)
    elif cmd == "eventos_registrar" and args:
        cmd_fora(args, EVENTOS)
    elif cmd == "publicidade_registrar":
        cmd_publicidade(args)
    elif cmd == "postar" and args:
        cmd_postar(args[0])
    else:
        sys.exit(__doc__)
