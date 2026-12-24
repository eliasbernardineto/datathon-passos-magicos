# Databricks notebook source
# MAGIC %md
# MAGIC # 01 · Bronze — ingestão da base PEDE (Passos Mágicos)
# MAGIC
# MAGIC **Objetivo:** carregar a planilha `BASE DE DADOS PEDE - DATATHON.xlsx` exatamente como ela veio, uma tabela por aba (2022 a 2025), sem regra de negócio.
# MAGIC
# MAGIC **Decisões desta camada**
# MAGIC
# MAGIC | Decisão | Motivo |
# MAGIC |---|---|
# MAGIC | Todas as colunas entram como texto (`STRING`) | A planilha mistura tipos na mesma coluna (ex.: `INDE 2024` tem números e a palavra `INCLUIR`, a idade de 2023 tem datas). Tipar aqui esconderia o problema; a tipagem é feita e auditada na Silver. |
# MAGIC | Nomes de coluna padronizados (`snake_case`, sem acento) | Evita aspas e erros de digitação nas consultas. O nome original fica documentado no comentário da tabela. |
# MAGIC | Nomes de avaliadores viram um código (`Avaliador-xxxxxxxx`) | A aba de 2025 traz nomes reais de avaliadores. Eles não são necessários para nenhuma análise, então não seguem para a camada analítica (minimização de dados, LGPD). |
# MAGIC | Colunas de controle `_aba_origem`, `_linha_origem`, `_arquivo_sha256`, `_ingerido_em` | Rastreabilidade: qualquer número do painel pode ser seguido até a linha da planilha. |
# MAGIC
# MAGIC **Origem do arquivo:** repositório oficial do curso, `FIAP/Pos_Tech_DTAT`, pasta `Fase 5/Datathon`, fixado no commit `c06a386` para que a carga seja reproduzível.

# COMMAND ----------

# MAGIC %pip install openpyxl --quiet

# COMMAND ----------

import hashlib
import os
import re
import shutil
import unicodedata
import urllib.request
from datetime import datetime, timezone

import pandas as pd
from pyspark.sql.types import StringType, StructField, StructType

# --- Parâmetros -----------------------------------------------------------------------------
EM_DATABRICKS = "DATABRICKS_RUNTIME_VERSION" in os.environ

if EM_DATABRICKS:
    dbutils.widgets.text("catalogo", "workspace", "Catálogo do Unity Catalog")
    CATALOGO = dbutils.widgets.get("catalogo")
else:  # execução local de teste (ver tests/run_local.py)
    CATALOGO = None

ESQUEMA_BRONZE = "passos_bronze"
NOME_ARQUIVO = "BASE DE DADOS PEDE - DATATHON.xlsx"
COMMIT_ORIGEM = "c06a3860973633958a959156c77795c6d02cbf81"
URL_ORIGEM = (
    "https://raw.githubusercontent.com/FIAP/Pos_Tech_DTAT/"
    f"{COMMIT_ORIGEM}/Fase%205/Datathon/BASE%20DE%20DADOS%20PEDE%20-%20DATATHON.xlsx"
)
SHA256_ESPERADO = "5012427bd235b7edf28746d771344c60481547c515b693e3771091b05b69fcd4"
ABAS = {2022: "PEDE2022", 2023: "PEDE2023", 2024: "PEDE2024", 2025: "PEDE2025"}

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1. Esquema, volume e localização do arquivo
# MAGIC
# MAGIC O arquivo é procurado nesta ordem: (1) volume `landing` do Unity Catalog; (2) cópia local em `data/raw/`, se existir (a planilha não é versionada neste repositório); (3) download do repositório da FIAP. Se nenhuma opção funcionar, o notebook para e explica como subir o arquivo manualmente.

# COMMAND ----------

if EM_DATABRICKS:
    spark.sql(f"USE CATALOG {CATALOGO}")
    spark.sql(f"CREATE SCHEMA IF NOT EXISTS {ESQUEMA_BRONZE} COMMENT 'Passos Mágicos · camada Bronze: dados brutos da planilha PEDE, sem regra de negócio.'")
    spark.sql(f"CREATE VOLUME IF NOT EXISTS {ESQUEMA_BRONZE}.landing COMMENT 'Arquivos de origem (planilha PEDE) exatamente como recebidos.'")
    PASTA_LANDING = f"/Volumes/{CATALOGO}/{ESQUEMA_BRONZE}/landing"
else:
    spark.sql(f"CREATE SCHEMA IF NOT EXISTS {ESQUEMA_BRONZE}")
    PASTA_LANDING = os.environ["PM_PASTA_LANDING"]

caminho_arquivo = os.path.join(PASTA_LANDING, NOME_ARQUIVO)
origem_utilizada = "volume landing (arquivo já existente)"

if not os.path.exists(caminho_arquivo):
    copia_repositorio = os.path.abspath(os.path.join(os.getcwd(), "..", "data", "raw", NOME_ARQUIVO))
    if os.path.exists(copia_repositorio):
        shutil.copyfile(copia_repositorio, caminho_arquivo)
        origem_utilizada = "cópia local em data/raw"
    else:
        try:
            urllib.request.urlretrieve(URL_ORIGEM, caminho_arquivo)
            origem_utilizada = f"download do repositório FIAP/Pos_Tech_DTAT (commit {COMMIT_ORIGEM[:7]})"
        except Exception as erro:  # sem saída para a internet ou domínio bloqueado
            raise RuntimeError(
                "Não encontrei a planilha e não consegui baixá-la. Envie o arquivo "
                f"'{NOME_ARQUIVO}' para o volume {PASTA_LANDING} "
                "(Catalog > passos_bronze > landing > Upload to this volume) e execute de novo."
            ) from erro

with open(caminho_arquivo, "rb") as arquivo:
    sha256_arquivo = hashlib.sha256(arquivo.read()).hexdigest()

print(f"Arquivo: {caminho_arquivo}")
print(f"Origem : {origem_utilizada}")
print(f"SHA-256: {sha256_arquivo}")
if sha256_arquivo != SHA256_ESPERADO:
    print("ATENÇÃO: o arquivo é diferente da versão usada no projeto (commit c06a386). "
          "Os números das análises podem mudar. Revise docs/qualidade_dos_dados.md.")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. Leitura das abas e gravação das tabelas Bronze

# COMMAND ----------

def normalizar_nome_coluna(nome: str) -> str:
    """'Nº Av' -> 'n_av' · 'Instituição de ensino' -> 'instituicao_de_ensino' · 'Ativo/ Inativo.1' -> 'ativo_inativo_1'."""
    sem_acento = unicodedata.normalize("NFKD", str(nome)).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "_", sem_acento.lower()).strip("_")


def limpar_celula(valor):
    """Célula vazia vira nulo; texto perde espaços nas pontas. Nenhum valor é alterado além disso."""
    if valor is None or (isinstance(valor, float) and valor != valor):  # None ou NaN
        return None
    texto = str(valor).strip()
    return texto if texto != "" else None


def pseudonimizar_avaliador(valor):
    """Mantém códigos já anonimizados ('Avaliador-12') e troca nomes reais por um código estável."""
    if valor is None or re.fullmatch(r"Avaliador-\d+", valor):
        return valor
    return "Avaliador-" + hashlib.sha256(valor.strip().upper().encode("utf-8")).hexdigest()[:8]


ingerido_em = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
resumo_carga = []

for ano, aba in ABAS.items():
    planilha = pd.read_excel(caminho_arquivo, sheet_name=aba, dtype=str, engine="openpyxl")
    colunas_originais = list(planilha.columns)
    planilha.columns = [normalizar_nome_coluna(c) for c in colunas_originais]
    assert len(set(planilha.columns)) == len(planilha.columns), f"Nomes de coluna repetidos na aba {aba}"

    qtd_linhas = len(planilha)
    dados = {}
    for coluna in planilha.columns:
        valores = [limpar_celula(v) for v in planilha[coluna].tolist()]
        if re.fullmatch(r"avaliador\d+", coluna):
            valores = [pseudonimizar_avaliador(v) for v in valores]
        dados[coluna] = valores

    dados["_ano_referencia"] = [str(ano)] * qtd_linhas
    dados["_aba_origem"] = [aba] * qtd_linhas
    dados["_linha_origem"] = [str(i + 2) for i in range(qtd_linhas)]  # linha 1 da planilha = cabeçalho
    dados["_arquivo_origem"] = [NOME_ARQUIVO] * qtd_linhas
    dados["_arquivo_sha256"] = [sha256_arquivo] * qtd_linhas
    dados["_ingerido_em"] = [ingerido_em] * qtd_linhas

    nomes = list(dados.keys())
    linhas = list(zip(*[dados[c] for c in nomes]))
    esquema = StructType([StructField(c, StringType(), True) for c in nomes])
    tabela = f"{ESQUEMA_BRONZE}.pede_{ano}"
    (spark.createDataFrame(linhas, schema=esquema)
          .write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(tabela))

    if EM_DATABRICKS:
        de_para = "; ".join(f"{n} = {o}" for n, o in zip(planilha.columns, colunas_originais))
        comentario = (f"Bronze · aba {aba} da planilha PEDE, sem transformação (tudo como texto). "
                      f"Grão: 1 linha por aluno no ano {ano}. Nomes originais das colunas: {de_para}").replace("'", "")
        spark.sql(f"COMMENT ON TABLE {tabela} IS '{comentario}'")

    resumo_carga.append((NOME_ARQUIVO, sha256_arquivo, origem_utilizada, aba, tabela,
                         str(qtd_linhas), str(len(colunas_originais)), ingerido_em))
    print(f"{tabela}: {qtd_linhas} linhas, {len(colunas_originais)} colunas de origem")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. Registro da carga
# MAGIC
# MAGIC Cada execução deixa uma linha por aba em `passos_bronze.controle_carga`, com o SHA-256 do arquivo. É a evidência de qual versão da planilha gerou os números.

# COMMAND ----------

colunas_controle = ["arquivo", "arquivo_sha256", "origem", "aba", "tabela_destino", "qtd_linhas", "qtd_colunas", "ingerido_em"]
esquema_controle = StructType([StructField(c, StringType(), True) for c in colunas_controle])
(spark.createDataFrame(resumo_carga, schema=esquema_controle)
      .write.mode("append").saveAsTable(f"{ESQUEMA_BRONZE}.controle_carga"))

if EM_DATABRICKS:
    spark.sql(f"COMMENT ON TABLE {ESQUEMA_BRONZE}.controle_carga IS "
              "'Bronze · histórico de cargas: uma linha por aba e por execução, com o SHA-256 do arquivo de origem.'")
    display(spark.table(f"{ESQUEMA_BRONZE}.controle_carga").orderBy("ingerido_em", "aba"))
