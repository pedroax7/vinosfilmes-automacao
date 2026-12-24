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
PASTA_RASCUNHOS_COLAB = RAIZ / "colaboradores" / "rascunhos"  # posts pedidos por colaboradores

PADRAO = {
    "telegram_offset": 0,
    "enviados": {},           # id -> id da mensagem da legenda no Telegram
    "status": {},             # id -> publicado / descartado / erro
    "legendas_editadas": {},  # id -> legenda nova que você mandou
    "publicados": [],         # histórico
}


def carregar() -> dict:
    dados = json.loads(ARQUIVO.read_text(encoding="utf-8")) if ARQUIVO.exists() else {}
    for chave, valor in PADRAO.items():
        dados.setdefault(chave, json.loads(json.dumps(valor)))
    return dados


def salvar(estado: dict) -> None:
    estado["publicados"] = estado["publicados"][-300:]
    existentes = {r["id"] for r in listar_rascunhos()}
    for chave in ("enviados", "status", "legendas_editadas"):
        estado[chave] = {k: v for k, v in estado[chave].items() if k in existentes}
    ARQUIVO.write_text(json.dumps(estado, ensure_ascii=False, indent=2), encoding="utf-8")


# ------------------------------------------------------------------
def _pasta(rascunho: dict) -> Path:
    return PASTA_RASCUNHOS_COLAB if rascunho.get("pedido") else PASTA_RASCUNHOS


def listar_rascunhos() -> list[dict]:
    """Rascunhos dos posts diários e dos pedidos de colaboradores."""
    rascunhos = []
    for arquivo in [*PASTA_RASCUNHOS.glob("*.json"), *PASTA_RASCUNHOS_COLAB.glob("*.json")]:
        try:
            rascunhos.append(json.loads(arquivo.read_text(encoding="utf-8")))
        except (json.JSONDecodeError, OSError):
            print(f"[aviso] rascunho ilegível: {arquivo.name}")
    rascunhos.sort(key=lambda r: (r.get("criado_em", 0), r.get("ordem", 0)))
    return rascunhos


def salvar_rascunho(rascunho: dict) -> None:
    _pasta(rascunho).mkdir(parents=True, exist_ok=True)
    (_pasta(rascunho) / f"{rascunho['id']}.json").write_text(
        json.dumps(rascunho, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def imagem_do_rascunho(rascunho: dict) -> Path:
    return _pasta(rascunho) / f"{rascunho['id']}.jpg"


def apagar_velhos(dias: int = 7) -> None:
    limite = time.time() - dias * 24 * 3600
    for r in listar_rascunhos():
        if r.get("criado_em", 0) < limite:
            (_pasta(r) / f"{r['id']}.json").unlink(missing_ok=True)
            imagem_do_rascunho(r).unlink(missing_ok=True)


# ------------------------------------------------------------------
# Fotos já usadas nos cards (para não repetir a mesma imagem no feed).
# Um arquivo de texto em cada pasta de rascunhos, uma linha por card:
#   <timestamp>\t<origem da imagem>\t<id do rascunho>
# Fica separado dos .json porque os rascunhos são apagados depois de 7 dias.
NOME_IMAGENS_USADAS = "imagens_usadas.txt"


def imagens_usadas() -> list[str]:
    """Origens das imagens já usadas, da mais recente para a mais antiga."""
    linhas = []
    for pasta in (PASTA_RASCUNHOS, PASTA_RASCUNHOS_COLAB):
        arquivo = pasta / NOME_IMAGENS_USADAS
        if arquivo.exists():
            for linha in arquivo.read_text(encoding="utf-8").splitlines():
                partes = linha.split("\t")
                if len(partes) >= 2 and partes[1]:
                    try:
                        linhas.append((float(partes[0]), partes[1]))
                    except ValueError:
                        pass
    for r in listar_rascunhos():
        if r.get("origem_imagem"):
            linhas.append((r.get("criado_em", 0), r["origem_imagem"]))
    linhas.sort(key=lambda x: -x[0])
    return [origem for _, origem in linhas]


def registrar_imagem(rascunho: dict, origem: str) -> None:
    pasta = _pasta(rascunho)
    pasta.mkdir(parents=True, exist_ok=True)
    with open(pasta / NOME_IMAGENS_USADAS, "a", encoding="utf-8") as f:
        f.write(f"{time.time():.0f}\t{origem}\t{rascunho['id']}\n")
