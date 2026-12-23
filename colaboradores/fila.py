"""Fila de pedidos dos colaboradores (aba separada dos posts diários).

Quem mexe em quê, para o Claude e o GitHub nunca editarem o mesmo arquivo:
- colaboradores/fila.json        -> só o GitHub (bot): pedidos recebidos e o que aconteceu com eles
- colaboradores/prints/          -> só o GitHub (bot): prints recebidos, apagados quando o pedido termina
- colaboradores/rascunhos/       -> o Claude cria os posts prontos (o GitHub apaga os antigos)
- colaboradores/recusas/         -> o Claude avisa que não vai fazer um pedido (o GitHub lê e apaga)
"""

import json
from pathlib import Path

PASTA = Path(__file__).resolve().parent
ARQUIVO_FILA = PASTA / "fila.json"
PASTA_PRINTS = PASTA / "prints"
PASTA_RASCUNHOS = PASTA / "rascunhos"
PASTA_RECUSAS = PASTA / "recusas"
DIAS_PARA_EXPIRAR = 3


def carregar() -> list[dict]:
    return json.loads(ARQUIVO_FILA.read_text(encoding="utf-8")) if ARQUIVO_FILA.exists() else []


def salvar(pedidos: list[dict]) -> None:
    pendentes = [p for p in pedidos if p.get("status") == "pendente"]
    resolvidos = [p for p in pedidos if p.get("status") != "pendente"]
    ARQUIVO_FILA.write_text(json.dumps(resolvidos[-50:] + pendentes, ensure_ascii=False, indent=2), encoding="utf-8")


def recusados() -> set[str]:
    return {a.stem for a in PASTA_RECUSAS.glob("*.json")}


def pendentes(rascunhos: list[dict]) -> list[dict]:
    """Pedidos que ainda não viraram post nem foram recusados."""
    atendidos = {r.get("pedido") for r in rascunhos} | recusados()
    return [p for p in carregar() if p.get("status") == "pendente" and p["id"] not in atendidos]
