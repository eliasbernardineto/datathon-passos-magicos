"""Conferência independente: recalcula números-chave direto da planilha de origem e compara com a camada Gold.

Este script não usa nenhum código do pipeline. Lê a planilha PEDE com pandas, aba por aba, e refaz as contas mais
simples (alunos, INDE médio, distribuição de Pedras, IDA e IEG médios). Se a ingestão ou a harmonização tivessem
perdido, duplicado ou trocado linhas, os números não bateriam. A única linha que o pipeline remove (um aluno
repetido na aba de 2025) está declarada em DUPLICADOS_DOCUMENTADOS.

Uso (depois de `python tests/run_local.py --exportar .local/export`):
    python tests/conferir_com_origem.py [caminho_da_planilha.xlsx]

Sem argumento, procura a planilha em data/raw/.
"""
from __future__ import annotations

import glob
import os
import sys

import pandas as pd

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ABAS = {2022: ("PEDE2022", "INDE 22", "Pedra 22"), 2023: ("PEDE2023", "INDE 2023", "Pedra 2023"),
        2024: ("PEDE2024", "INDE 2024", "Pedra 2024"), 2025: ("PEDE2025", "INDE 2025", "Pedra 2025")}
# Único ajuste de linhas feito pelo pipeline: um aluno aparece duas vezes na aba de 2025, com RAs diferentes.
# A segunda ocorrência é removida na Silver (verificações R02 e V05 em docs/qualidade_dos_dados.md).
DUPLICADOS_DOCUMENTADOS = {2025: ["RA-536"]}
PEDRAS = {"quartzo": "Quartzo", "agata": "Ágata", "ágata": "Ágata", "ametista": "Ametista", "topazio": "Topázio", "topázio": "Topázio"}


def numero(serie):
    """Converte para número aceitando vírgula decimal; texto que não é número vira vazio."""
    return pd.to_numeric(serie.astype(str).str.strip().str.replace(",", ".", regex=False), errors="coerce")


def da_planilha(caminho):
    linhas = []
    for ano, (aba, coluna_inde, coluna_pedra) in ABAS.items():
        dados = pd.read_excel(caminho, sheet_name=aba, dtype=object)
        dados = dados.loc[:, ~dados.columns.duplicated()]
        dados = dados[dados["RA"].notna()]
        dados = dados[~dados["RA"].astype(str).str.strip().isin(DUPLICADOS_DOCUMENTADOS.get(ano, []))]
        inde = numero(dados[coluna_inde])
        avaliados = dados[inde.notna()]
        pedra = avaliados[coluna_pedra].astype(str).str.strip().str.lower().map(PEDRAS)
        linhas.append({"ano": ano, "linhas": len(dados), "avaliados": len(avaliados), "inde_medio": inde.mean(),
                       "ida_medio": numero(avaliados["IDA"]).mean(), "ieg_medio": numero(avaliados["IEG"]).mean(),
                       "pct_topazio": 100 * (pedra == "Topázio").mean(), "pct_quartzo": 100 * (pedra == "Quartzo").mean()})
    return pd.DataFrame(linhas).set_index("ano")


def da_camada_gold(pasta_export):
    fato = pd.read_parquet(os.path.join(pasta_export, "passos_gold.fato_aluno_ano.parquet"))
    linhas = []
    for ano, grupo in fato.groupby("ano"):
        avaliados = grupo[grupo.avaliado]
        linhas.append({"ano": int(ano), "linhas": len(grupo), "avaliados": len(avaliados), "inde_medio": avaliados.inde.mean(),
                       "ida_medio": avaliados.ida.mean(), "ieg_medio": avaliados.ieg.mean(),
                       "pct_topazio": 100 * (avaliados.pedra == "Topázio").mean(), "pct_quartzo": 100 * (avaliados.pedra == "Quartzo").mean()})
    return pd.DataFrame(linhas).set_index("ano")


if __name__ == "__main__":
    candidatos = sys.argv[1:] or glob.glob(os.path.join(RAIZ, "data", "raw", "*.xlsx"))
    if not candidatos:
        sys.exit("Planilha não encontrada. Informe o caminho ou coloque o arquivo em data/raw/ (veja data/raw/README.md).")
    origem, gold = da_planilha(candidatos[0]), da_camada_gold(os.path.join(RAIZ, ".local", "export"))
    comparacao = origem.round(3).join(gold.round(3), lsuffix="_planilha", rsuffix="_gold")
    comparacao = comparacao[[f"{coluna}_{lado}" for coluna in origem.columns for lado in ("planilha", "gold")]]
    pd.set_option("display.width", 250, "display.max_columns", 30)
    print(comparacao.T)
    diferencas = (origem - gold).abs()
    tolerancia = pd.Series({"linhas": 0, "avaliados": 0, "inde_medio": 0.0005, "ida_medio": 0.0005, "ieg_medio": 0.0005, "pct_topazio": 0.005, "pct_quartzo": 0.005})
    fora = diferencas.gt(tolerancia, axis=1)
    if fora.any().any():
        print("\nDIFERENÇAS ENTRE A PLANILHA E A CAMADA GOLD:")
        print(diferencas[fora].dropna(how="all").dropna(axis=1, how="all"))
        sys.exit(1)
    print(f"\nOK: {origem.size} números recalculados da planilha conferem com a camada Gold ({len(origem)} anos x {origem.shape[1]} medidas).")
