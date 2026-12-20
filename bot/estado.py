"""Guarda a memória da automação (o que já foi usado, rascunhos pendentes etc.)
num arquivo estado.json, que o GitHub salva de volta no repositório a cada execução."""

import json
from pathlib import Path

ARQUIVO = Path(__file__).resolve().parent.parent / "estado.json"

PADRAO = {
    "telegram_offset": 0,
    "links_usados": [],      # links de notícias já postadas ou descartadas
    "publicados": [],        # histórico dos posts publicados
    "rascunhos": {},         # id -> rascunho
    "horarios_feitos": {},   # "2026-12-20" -> ["09:00", ...]
}


def carregar() -> dict:
    if ARQUIVO.exists():
        dados = json.loads(ARQUIVO.read_text(encoding="utf-8"))
    else:
        dados = {}
    for chave, valor in PADRAO.items():
        dados.setdefault(chave, json.loads(json.dumps(valor)))
    return dados


def salvar(estado: dict) -> None:
    # Não deixa o arquivo crescer para sempre
    estado["links_usados"] = estado["links_usados"][-1000:]
    estado["publicados"] = estado["publicados"][-300:]
    dias = sorted(estado["horarios_feitos"])
    for dia in dias[:-7]:
        del estado["horarios_feitos"][dia]
    ARQUIVO.write_text(json.dumps(estado, ensure_ascii=False, indent=2), encoding="utf-8")
