"""Executa os notebooks do projeto em um Spark local, para validar a lógica fora do Databricks.

Uso:
    python tests/run_local.py                 # roda o pipeline (01 a 04, 06 e 07) e confere as definições do dashboard e do Genie (08 e 09)
    python tests/run_local.py --ate 02        # para depois do notebook 02
    python tests/run_local.py --exportar DIR  # grava as tabelas Silver/Gold em parquet + csv

O que muda em relação ao Databricks (somente aqui, os notebooks são os mesmos arquivos):
  * `USE CATALOG` é ignorado (o Spark local não tem Unity Catalog);
  * `CREATE OR REPLACE TABLE x AS` vira `DROP TABLE IF EXISTS x` + `CREATE TABLE x USING parquet AS`;
  * comentários, tags e constraints do Unity Catalog são ignorados.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import time

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PASTA_NOTEBOOKS = os.path.join(RAIZ, "notebooks")
IGNORAR_LOCAL = re.compile(
    r"^\s*(USE\s+CATALOG|COMMENT\s+ON|ALTER\s+TABLE\s+\S+\s+(ADD\s+CONSTRAINT|SET\s+TAGS|ALTER\s+COLUMN\s+\S+\s+SET\s+NOT\s+NULL)"
    r"|ALTER\s+SCHEMA|CREATE\s+VOLUME|OPTIMIZE|ANALYZE)\b", re.I)


def criar_spark(pasta_trabalho: str):
    import shutil

    from pyspark.sql import SparkSession

    # o catálogo local vive só na memória: tabelas de uma execução anterior ficariam órfãs no disco e impediriam recriá-las
    shutil.rmtree(os.path.join(pasta_trabalho, "spark-warehouse"), ignore_errors=True)
    return (SparkSession.builder.master("local[2]").appName("passos-magicos-local")
            .config("spark.sql.warehouse.dir", os.path.join(pasta_trabalho, "spark-warehouse"))
            .config("spark.ui.enabled", "false")
            .config("spark.sql.shuffle.partitions", "4")
            .config("spark.driver.memory", "3g")
            .config("spark.sql.session.timeZone", "America/Sao_Paulo")
            .config("spark.sql.ansi.enabled", "true")  # mesmo padrão do Databricks SQL
            .getOrCreate())


def celulas_sql(caminho: str):
    """Devolve os comandos SQL de um notebook em formato-fonte do Databricks (.sql)."""
    with open(caminho, encoding="utf-8") as arquivo:
        texto = arquivo.read()
    for celula in re.split(r"^-- COMMAND -+\s*$", texto, flags=re.M):
        linhas = [l for l in celula.splitlines()
                  if not l.startswith("-- MAGIC") and not l.startswith("-- Databricks notebook source")]
        corpo = "\n".join(linhas).strip()
        for comando in re.split(r";\s*(?:\n|$)", corpo):
            sem_comentario = "\n".join(l for l in comando.splitlines() if not l.strip().startswith("--")).strip()
            if sem_comentario:
                yield comando.strip()


def executar_sql(spark, comando: str, mostrar: bool = False):
    if IGNORAR_LOCAL.match("\n".join(l for l in comando.splitlines() if not l.strip().startswith("--")).strip()):
        return None
    m = re.search(r"CREATE\s+OR\s+REPLACE\s+TABLE\s+([\w.]+)\s+AS\b", comando, flags=re.I)
    if m:
        spark.sql(f"DROP TABLE IF EXISTS {m.group(1)}")
        comando = comando[:m.start()] + f"CREATE TABLE {m.group(1)} USING parquet AS" + comando[m.end():]
    df = spark.sql(comando)
    if mostrar and df.columns:
        df.show(30, truncate=60)
    return df


def rodar_notebook_sql(spark, nome: str, mostrar: bool = False, pasta_respostas: str | None = None):
    """Executa um notebook SQL. Com `pasta_respostas`, grava em CSV o resultado das consultas identificadas (`-- 1a. título`)."""
    inicio = time.time()
    n = 0
    for comando in celulas_sql(os.path.join(PASTA_NOTEBOOKS, nome)):
        try:
            df = executar_sql(spark, comando, mostrar=mostrar)
        except Exception as erro:
            print(f"\n[ERRO] {nome} · comando {n + 1}:\n{comando[:1500]}\n", file=sys.stderr)
            raise erro
        identificacao = re.match(r"^-- (\d+[a-z])\. ", comando)
        if pasta_respostas and identificacao and df is not None and df.columns:
            df.limit(60).toPandas().to_csv(os.path.join(pasta_respostas, f"{identificacao.group(1)}.csv"), index=False)
        n += 1
    print(f"[ok] {nome}: {n} comandos em {time.time() - inicio:.1f}s")


def rodar_notebook_python(spark, nome: str):
    inicio = time.time()
    caminho = os.path.join(PASTA_NOTEBOOKS, nome)
    with open(caminho, encoding="utf-8") as arquivo:
        codigo = arquivo.read()
    contexto = {"spark": spark, "display": lambda df: df.show(30, truncate=60), "__name__": "__notebook__", "__file__": caminho}
    exec(compile(codigo, caminho, "exec"), contexto)
    print(f"[ok] {nome} em {time.time() - inicio:.1f}s")
    return contexto


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ate", default="99", help="último notebook a executar (prefixo numérico, ex.: 02)")
    parser.add_argument("--trabalho", default=os.path.join(RAIZ, ".local"), help="pasta de trabalho do Spark local")
    parser.add_argument("--exportar", default=None, help="pasta para exportar Silver/Gold em parquet e csv")
    parser.add_argument("--mostrar", action="store_true", help="imprime o resultado dos SELECTs")
    args = parser.parse_args()

    os.makedirs(args.trabalho, exist_ok=True)
    os.makedirs(os.path.join(RAIZ, "data", "raw"), exist_ok=True)       # a planilha é baixada para cá na primeira execução
    os.environ["PM_PASTA_LANDING"] = os.path.join(RAIZ, "data", "raw")
    spark = criar_spark(args.trabalho)
    spark.sparkContext.setLogLevel("ERROR")

    notebooks = sorted(n for n in os.listdir(PASTA_NOTEBOOKS) if re.match(r"^\d\d_", n))
    for nome in notebooks:
        prefixo = nome[:2]
        if prefixo > args.ate or prefixo in {"00", "05", "10"}:   # 00 orquestra; 05 precisa do Unity Catalog; 10 conversa com o Genie.
            # 08 e 09 rodam aqui em modo local: montam e conferem as definições e gravam os arquivos em dashboards/ e genie/
            continue
        if nome.endswith(".py"):
            rodar_notebook_python(spark, nome)
        else:
            pasta_respostas = None
            if args.exportar and prefixo == "06":
                pasta_respostas = os.path.join(args.exportar, "respostas")
                os.makedirs(pasta_respostas, exist_ok=True)
            rodar_notebook_sql(spark, nome, mostrar=args.mostrar, pasta_respostas=pasta_respostas)

    if args.exportar:
        os.makedirs(args.exportar, exist_ok=True)
        for esquema in ("passos_silver", "passos_gold"):
            if not spark.catalog.databaseExists(esquema):
                continue
            for tabela in spark.catalog.listTables(esquema):
                if tabela.isTemporary:
                    continue
                pdf = spark.table(f"{esquema}.{tabela.name}").toPandas()
                pdf.to_parquet(os.path.join(args.exportar, f"{esquema}.{tabela.name}.parquet"), index=False)
                pdf.to_csv(os.path.join(args.exportar, f"{esquema}.{tabela.name}.csv"), index=False)
                print(f"exportado {esquema}.{tabela.name}: {len(pdf)} linhas")
    spark.stop()


if __name__ == "__main__":
    main()
