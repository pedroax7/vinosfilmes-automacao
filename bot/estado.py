"""Memória da automação.

São dois tipos de arquivo, para que o Claude (de manhã) e o GitHub (a cada 15 min)
nunca editem o mesmo arquivo ao mesmo tempo:

- rascunhos/<id>.json e rascunhos/<id>.jpg -> criados pelo Claude, uma vez por dia
- estado.json -> atualizado só pelo GitHub (o que foi enviado, aprovado, publicado...)
"""

import json
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ARQUIVO = RAIZ / "estado.json"
PASTA_RASCUNHOS = RAIZ / "rascunhos"

PADRAO = {
    "telegram_offset": 0,
    "enviados": {},           # id -> id da mensagem da legenda no Telegram
    "status": {},             # id -> publicado / descartado / erro
    "legendas_editadas": {},  # id -> legenda nova que você mandou
    "publicados": [],         # histórico
    "pedidos": [],            # notícias mandadas por colaboradores (fila para o Claude)
}


def carregar() -> dict:
    dados = json.loads(ARQUIVO.read_text(encoding="utf-8")) if ARQUIVO.exists() else {}
    for chave, valor in PADRAO.items():
        dados.setdefault(chave, json.loads(json.dumps(valor)))
    return dados


def salvar(estado: dict) -> None:
    estado["publicados"] = estado["publicados"][-300:]
    pendentes = [p for p in estado["pedidos"] if p.get("status") == "pendente"]
    resolvidos = [p for p in estado["pedidos"] if p.get("status") != "pendente"]
    estado["pedidos"] = resolvidos[-50:] + pendentes
    existentes = {r["id"] for r in listar_rascunhos()}
    for chave in ("enviados", "status", "legendas_editadas"):
        estado[chave] = {k: v for k, v in estado[chave].items() if k in existentes}
    ARQUIVO.write_text(json.dumps(estado, ensure_ascii=False, indent=2), encoding="utf-8")


# ------------------------------------------------------------------
def listar_rascunhos() -> list[dict]:
    rascunhos = []
    for arquivo in PASTA_RASCUNHOS.glob("*.json"):
        try:
            rascunhos.append(json.loads(arquivo.read_text(encoding="utf-8")))
        except (json.JSONDecodeError, OSError):
            print(f"[aviso] rascunho ilegível: {arquivo.name}")
    rascunhos.sort(key=lambda r: (r.get("criado_em", 0), r.get("ordem", 0)))
    return rascunhos


def salvar_rascunho(rascunho: dict) -> None:
    PASTA_RASCUNHOS.mkdir(exist_ok=True)
    (PASTA_RASCUNHOS / f"{rascunho['id']}.json").write_text(
        json.dumps(rascunho, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def imagem_do_rascunho(rascunho: dict) -> Path:
    return PASTA_RASCUNHOS / f"{rascunho['id']}.jpg"


def apagar_velhos(dias: int = 7) -> None:
    limite = time.time() - dias * 24 * 3600
    for r in listar_rascunhos():
        if r.get("criado_em", 0) < limite:
            (PASTA_RASCUNHOS / f"{r['id']}.json").unlink(missing_ok=True)
            imagem_do_rascunho(r).unlink(missing_ok=True)
