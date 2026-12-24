# Databricks notebook source
# MAGIC %md
# MAGIC # 00 · Executar o projeto de ponta a ponta
# MAGIC
# MAGIC Roda todos os notebooks na ordem, do arquivo de origem até o dashboard publicado e o agente Genie validado. Serve para **reproduzir o projeto do zero** em um workspace Databricks Free Edition.
# MAGIC
# MAGIC | Passo | Notebook | O que entrega |
# MAGIC |---|---|---|
# MAGIC | 1 | `01_bronze_ingestao` | Planilha PEDE baixada do repositório oficial, conferida por hash e gravada como veio (4 tabelas Bronze) |
# MAGIC | 2 | `02_silver_harmonizacao` | Um esquema único para os 4 anos, aluno identificado entre anos, fases e defasagem comparáveis |
# MAGIC | 3 | `03_gold_camada_analitica` | Dimensões e fatos prontos para análise, com a regra de prioridade de acompanhamento |
# MAGIC | 4 | `04_qualidade_dados` | 40 verificações de qualidade gravadas em tabela |
# MAGIC | 5 | `05_semantica_unity_catalog` | Comentários, chaves, tags, dicionário de dados e a metric view `metricas_pede` |
# MAGIC | 6 | `06_respostas_perguntas_negocio` | As 11 perguntas do enunciado respondidas em SQL, com leitura de cada resultado |
# MAGIC | 7 | `07_modelo_risco` | Estudo de viabilidade do modelo preditivo de risco |
# MAGIC | 8 | `08_genie_agente` | Agente Genie configurado (contexto, métricas, exemplos, perguntas sugeridas e de validação) |
# MAGIC | 9 | `09_dashboard_aibi` | Dashboard AI/BI criado, publicado e ligado ao agente Genie |
# MAGIC | 10 | `10_validacao_genie` | Respostas do Genie comparadas com SQL de referência e explorações encadeadas |
# MAGIC
# MAGIC **Tempo esperado:** cerca de 15 minutos em computação serverless. O passo 10 é o mais demorado, porque conversa com o Genie.
# MAGIC
# MAGIC **Parâmetros**
# MAGIC * `catalogo`: catálogo do Unity Catalog onde os esquemas `passos_bronze`, `passos_silver` e `passos_gold` serão criados. No Free Edition, é `workspace`.
# MAGIC * `validar_genie`: use `nao` para pular o passo 10 (por exemplo, quando a cota diária de computação estiver no fim).

# COMMAND ----------

dbutils.widgets.text("catalogo", "workspace", "Catálogo do Unity Catalog")
dbutils.widgets.dropdown("validar_genie", "sim", ["sim", "nao"], "Rodar a validação do Genie (passo 10)")
CATALOGO = dbutils.widgets.get("catalogo")

PASSOS = [
    "01_bronze_ingestao",
    "02_silver_harmonizacao",
    "03_gold_camada_analitica",
    "04_qualidade_dados",
    "05_semantica_unity_catalog",
    "06_respostas_perguntas_negocio",
    "07_modelo_risco",
    "08_genie_agente",
    "09_dashboard_aibi",
    "10_validacao_genie",
]
if dbutils.widgets.get("validar_genie") == "nao":
    PASSOS.remove("10_validacao_genie")

# COMMAND ----------

import time

duracoes = []
for passo in PASSOS:
    inicio = time.time()
    dbutils.notebook.run(f"./{passo}", 3600, {"catalogo": CATALOGO})
    duracoes.append((passo, round(time.time() - inicio)))
    print(f"[ok] {passo} em {duracoes[-1][1]}s")
print(f"\nPipeline concluído em {sum(d for _, d in duracoes)}s.")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Conferência final

# COMMAND ----------

spark.sql(f"USE CATALOG {CATALOGO}")
display(spark.sql("SELECT resultado, count(*) AS verificacoes FROM passos_gold.qualidade_dados GROUP BY resultado ORDER BY resultado"))
display(spark.sql("SELECT entrega, nome, url, observacao, atualizado_em FROM passos_gold.registro_entregas ORDER BY entrega"))

falhas = spark.sql("SELECT count(*) FROM passos_gold.qualidade_dados WHERE resultado = 'Falha'").first()[0]
assert falhas == 0, f"{falhas} verificação(ões) de qualidade falharam: veja passos_gold.qualidade_dados"
