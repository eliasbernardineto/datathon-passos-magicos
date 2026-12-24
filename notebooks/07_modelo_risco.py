# Databricks notebook source
# MAGIC %md
# MAGIC # 07 · Modelo preditivo de risco: estudo de viabilidade
# MAGIC
# MAGIC **Pergunta 9 do enunciado:** *"caso a estrutura temporal e os rótulos permitam, investigue a viabilidade de um modelo preditivo".*
# MAGIC
# MAGIC **A estrutura permite?** Sim, com ressalvas.
# MAGIC
# MAGIC * **Estrutura temporal:** com o `id_aluno` estável existem três pares de anos seguidos (2022 → 2023, 2023 → 2024, 2024 → 2025). Dá para treinar com o passado e testar no ano seguinte, que é como o modelo seria usado.
# MAGIC * **Rótulos:** a planilha não traz um rótulo de "aluno em risco". Construímos dois, olhando o ano seguinte:
# MAGIC   * `nao_voltou` — o aluno não aparece na base do ano seguinte (sinal de saída do programa);
# MAGIC   * `saiu_ou_quartzo` — não voltou **ou** ficou na Pedra Quartzo.
# MAGIC * **Ressalvas:** a planilha não registra o motivo da saída, e são só três transições.
# MAGIC
# MAGIC **Desenho do teste**
# MAGIC
# MAGIC | Item | Escolha | Motivo |
# MAGIC |---|---|---|
# MAGIC | População | Alunos avaliados das fases Alfa a 6 | Quem conclui a Fase 7 sai da base por formatura, não por evasão |
# MAGIC | Treino | Alunos de 2022 e 2023 | O resultado deles (2023 e 2024) já era conhecido |
# MAGIC | Teste | Alunos de 2024 | O modelo não viu esse ano; o resultado é o de 2025 |
# MAGIC | Variáveis | Indicadores do ano, fase, tempo de casa, idade | Só informação disponível no fechamento do ano |
# MAGIC | Fora do modelo | Gênero e tipo de escola | Prioridade de acompanhamento não deve depender de atributos que o aluno não controla |
# MAGIC | Comparação | A regra de pontos da camada Gold, o INDE sozinho e o IEG sozinho | Um modelo só se justifica se superar o que é simples e explicável |
# MAGIC
# MAGIC **Como ler as métricas**
# MAGIC
# MAGIC * **AUC:** de 0,5 (ordena os alunos ao acaso) a 1,0 (ordena perfeitamente).
# MAGIC * **Taxa nos 20% de maior risco:** dos alunos que a abordagem coloca no topo, quantos de fato tiveram o desfecho.
# MAGIC * **Captura:** de todos os alunos que tiveram o desfecho, quantos estavam nesses 20%.

# COMMAND ----------

import os

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

if "DATABRICKS_RUNTIME_VERSION" in os.environ:
    dbutils.widgets.text("catalogo", "workspace", "Catálogo do Unity Catalog")
    spark.sql(f"USE CATALOG {dbutils.widgets.get('catalogo')}")

CONSULTA = """
SELECT id_aluno, ano,
       ieg, ida, ipv, ips, iaa, ian, inde,
       defasagem_harmonizada, fase_harmonizada, anos_no_programa, idade,
       CAST(NOT autoavaliacao_respondida AS INT)  AS nao_respondeu_autoavaliacao,
       CAST(ingressante_no_ano AS INT)            AS novato,
       coalesce(variacao_inde, 0.0)               AS variacao_inde,
       CAST(genero = 'Feminino' AS INT)           AS feminino,
       CAST(tipo_instituicao = 'Pública' AS INT)  AS escola_publica,
       pontos_de_atencao,
       prioridade_acompanhamento,
       CAST(NOT presente_no_ano_seguinte AS INT)  AS nao_voltou,
       CAST((NOT presente_no_ano_seguinte) OR coalesce(pedra_ano_seguinte = 'Quartzo', false) AS INT) AS saiu_ou_quartzo
FROM passos_gold.fato_aluno_ano
WHERE avaliado AND fase_harmonizada <= 6 {filtro}
"""
historico = spark.sql(CONSULTA.format(filtro="AND ano <= 2024")).toPandas()
atual = spark.sql(CONSULTA.format(filtro="AND ano = 2025")).toPandas()

VARIAVEIS = ["ieg", "ida", "ipv", "ips", "iaa", "ian", "defasagem_harmonizada", "fase_harmonizada",
             "anos_no_programa", "idade", "nao_respondeu_autoavaliacao", "novato", "variacao_inde"]
for tabela in (historico, atual):
    tabela[VARIAVEIS + ["inde", "pontos_de_atencao"]] = tabela[VARIAVEIS + ["inde", "pontos_de_atencao"]].astype(float)

treino = historico[historico["ano"] <= 2023]
teste = historico[historico["ano"] == 2024]
print(f"Treino (2022 e 2023): {len(treino)} alunos-ano · Teste (2024): {len(teste)} alunos")
print(historico.groupby("ano")[["nao_voltou", "saiu_ou_quartzo"]].mean().round(3).rename(
    columns={"nao_voltou": "taxa de não voltou", "saiu_ou_quartzo": "taxa de saiu ou Quartzo"}))

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1. Modelos e comparações

# COMMAND ----------

def regressao_logistica():
    return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression(max_iter=2000))


def gradient_boosting():
    return HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=200, random_state=7)


def avaliar(y_real, pontuacao):
    """AUC, taxa do desfecho nos 20% de maior pontuação e captura (parcela dos desfechos que cai nesses 20%)."""
    ordem = np.argsort(-np.asarray(pontuacao), kind="stable")
    topo = ordem[: int(round(len(ordem) * 0.20))]
    y = np.asarray(y_real)
    return (round(float(roc_auc_score(y, pontuacao)), 3),
            round(float(y[topo].mean()) * 100, 1),
            round(float(y[topo].sum() / y.sum()) * 100, 1))


resultados = []
coeficientes = []
for alvo, nome_alvo in (("nao_voltou", "Não voltou no ano seguinte"), ("saiu_ou_quartzo", "Não voltou ou ficou em Quartzo")):
    taxa_base = round(float(teste[alvo].mean()) * 100, 1)

    logistica = regressao_logistica().fit(treino[VARIAVEIS], treino[alvo])
    boosting = gradient_boosting().fit(treino[VARIAVEIS], treino[alvo])
    com_perfil = regressao_logistica().fit(treino[VARIAVEIS + ["feminino", "escola_publica"]], treino[alvo])

    abordagens = {
        "Modelo: regressão logística": logistica.predict_proba(teste[VARIAVEIS])[:, 1],
        "Modelo: gradient boosting": boosting.predict_proba(teste[VARIAVEIS])[:, 1],
        "Modelo: regressão logística + gênero e tipo de escola": com_perfil.predict_proba(teste[VARIAVEIS + ["feminino", "escola_publica"]])[:, 1],
        "Regra de pontos da camada Gold (0 a 7)": teste["pontos_de_atencao"],
        "INDE sozinho (quanto menor, maior o risco)": -teste["inde"],
        "IEG sozinho (quanto menor, maior o risco)": -teste["ieg"],
    }
    for abordagem, pontuacao in abordagens.items():
        auc, taxa_topo, captura = avaliar(teste[alvo], pontuacao)
        resultados.append((nome_alvo, abordagem, auc, taxa_topo, captura, taxa_base))

    for variavel, coef in zip(VARIAVEIS, logistica[-1].coef_[0]):
        coeficientes.append((nome_alvo, variavel, round(float(coef), 2)))

validacao = pd.DataFrame(resultados, columns=["desfecho", "abordagem", "auc", "taxa_nos_20pct_de_maior_risco",
                                              "captura_nos_20pct", "taxa_geral_no_teste"])
(spark.createDataFrame(validacao).write.mode("overwrite").option("overwriteSchema", "true")
      .saveAsTable("passos_gold.modelo_risco_validacao"))
display(spark.table("passos_gold.modelo_risco_validacao"))

# COMMAND ----------

# MAGIC %md
# MAGIC ### Leitura
# MAGIC
# MAGIC * **Um modelo é viável.** Treinado em 2022 e 2023 e testado em 2024, a regressão logística chega a AUC de 0,727 para "não voltou" e 0,797 para "não voltou ou ficou em Quartzo". Entre os 20% de maior risco segundo o modelo, 54,7% não voltaram, contra 27,8% no geral.
# MAGIC * **Mas o ganho sobre o simples é pequeno.** A regra de pontos, que qualquer pessoa confere à mão, tem AUC de 0,697 e 0,766: cerca de 0,03 abaixo do modelo. Nos 20% de maior pontuação pela regra, 53,2% não voltaram, quase o mesmo que no modelo. O INDE sozinho (0,711 e 0,792) e o IEG sozinho (0,714 e 0,774) ficam no mesmo patamar.
# MAGIC * **O modelo mais complexo não ajuda.** O gradient boosting (0,717 e 0,773) fica abaixo da regressão logística. Com 1.760 exemplos de treino, não há sinal extra para um modelo mais flexível capturar.
# MAGIC * **Gênero e tipo de escola não melhoram a previsão** (0,724 e 0,792 com eles, contra 0,727 e 0,797 sem), o que confirma a decisão de deixá-los fora.
# MAGIC
# MAGIC **Recomendação:** usar a **regra de pontos** como instrumento oficial de priorização, porque é transparente e auditável, e manter o modelo como segunda opinião. Reavaliar quando houver mais anos de dados e, principalmente, quando o motivo da saída passar a ser registrado.

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. O que o modelo aprendeu
# MAGIC
# MAGIC Coeficientes da regressão logística com variáveis padronizadas. Negativo: quanto maior a variável, menor o risco. Quanto maior o valor absoluto, maior o peso.

# COMMAND ----------

pesos = (pd.DataFrame(coeficientes, columns=["desfecho", "variavel", "peso"])
           .pivot(index="variavel", columns="desfecho", values="peso").reset_index())
pesos = pesos.rename(columns={"Não voltou no ano seguinte": "peso_nao_voltou",
                              "Não voltou ou ficou em Quartzo": "peso_saiu_ou_quartzo"})
pesos["ordem_de_importancia"] = pesos["peso_nao_voltou"].abs().rank(ascending=False, method="first").astype(int)
(spark.createDataFrame(pesos[["ordem_de_importancia", "variavel", "peso_nao_voltou", "peso_saiu_ou_quartzo"]])
      .write.mode("overwrite").option("overwriteSchema", "true").saveAsTable("passos_gold.modelo_risco_pesos"))
display(spark.table("passos_gold.modelo_risco_pesos").orderBy("ordem_de_importancia"))

# COMMAND ----------

# MAGIC %md
# MAGIC **Leitura.** O engajamento (IEG) é a variável de maior peso nos dois desfechos (-0,65 e -0,59), o que confirma a escolha de dar a ele até 3 dos 7 pontos da regra. Para a saída do programa, o tempo de casa vem em seguida (-0,33): quanto mais anos no programa, menor a chance de sair. O IPS pesa pouco na saída (-0,09), coerente com a resposta da pergunta 5.

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. Aplicação em 2025
# MAGIC
# MAGIC O modelo final é treinado com os três anos de histórico (2022 a 2024) e aplicado aos alunos de 2025. O resultado fica em `passos_gold.risco_modelo_2025`, ao lado da prioridade dada pela regra, para que as duas visões possam ser comparadas.

# COMMAND ----------

modelo_final = regressao_logistica().fit(historico[VARIAVEIS], historico["nao_voltou"])
atual = atual.assign(probabilidade_de_nao_voltar=np.round(modelo_final.predict_proba(atual[VARIAVEIS])[:, 1], 3))
corte_topo = atual["probabilidade_de_nao_voltar"].quantile(0.80)
atual["entre_os_20pct_de_maior_risco_no_modelo"] = atual["probabilidade_de_nao_voltar"] >= corte_topo

saida = atual[["id_aluno", "ano", "probabilidade_de_nao_voltar", "entre_os_20pct_de_maior_risco_no_modelo",
               "pontos_de_atencao", "prioridade_acompanhamento"]].copy()
saida["pontos_de_atencao"] = saida["pontos_de_atencao"].astype(int)
(spark.createDataFrame(saida).write.mode("overwrite").option("overwriteSchema", "true")
      .saveAsTable("passos_gold.risco_modelo_2025"))

concordancia = pd.crosstab(atual["prioridade_acompanhamento"], atual["entre_os_20pct_de_maior_risco_no_modelo"])
concordancia.columns = ["fora dos 20% do modelo", "nos 20% do modelo"]
print("Regra de pontos x modelo, alunos de 2025 (fases Alfa a 6 na escala harmonizada):")
print(concordancia)
alta = atual["prioridade_acompanhamento"] == "1. Alta"
print(f"\nDos {int(atual['entre_os_20pct_de_maior_risco_no_modelo'].sum())} alunos que o modelo coloca nos 20% de maior risco, "
      f"{int((alta & atual['entre_os_20pct_de_maior_risco_no_modelo']).sum())} já estão em prioridade Alta pela regra.")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 4. Documentação das tabelas no Unity Catalog

# COMMAND ----------

DOCUMENTACAO = {
    "passos_gold.modelo_risco_validacao": (
        "Validação do estudo de modelo preditivo de risco. Grão: uma linha por desfecho e abordagem (modelos, regra de pontos, INDE e IEG sozinhos). Treino em 2022 e 2023, teste em 2024.",
        {"desfecho": "O que se tenta prever: 'Não voltou no ano seguinte' ou 'Não voltou ou ficou em Quartzo'.",
         "abordagem": "Forma de ordenar os alunos por risco: modelos estatísticos, regra de pontos da camada Gold, INDE sozinho ou IEG sozinho.",
         "auc": "Qualidade da ordenação no ano de teste: 0,5 = ao acaso, 1,0 = perfeita.",
         "taxa_nos_20pct_de_maior_risco": "Percentual de alunos com o desfecho entre os 20% que a abordagem aponta como de maior risco.",
         "captura_nos_20pct": "Percentual de todos os alunos com o desfecho que estão nesses 20%.",
         "taxa_geral_no_teste": "Percentual de alunos com o desfecho no ano de teste inteiro (referência)."}),
    "passos_gold.modelo_risco_pesos": (
        "Pesos (coeficientes padronizados) da regressão logística do estudo de risco. Grão: uma linha por variável.",
        {"ordem_de_importancia": "Posição da variável pelo tamanho do peso para o desfecho 'não voltou' (1 = maior).",
         "variavel": "Variável usada no modelo.",
         "peso_nao_voltou": "Peso para o desfecho 'não voltou no ano seguinte'. Negativo: quanto maior a variável, menor o risco.",
         "peso_saiu_ou_quartzo": "Peso para o desfecho 'não voltou ou ficou em Quartzo'."}),
    "passos_gold.risco_modelo_2025": (
        "Probabilidade estimada de o aluno do último ano não voltar no ano seguinte, segundo a regressão logística, ao lado da prioridade dada pela regra de pontos. Grão: uma linha por aluno. Uso: segunda opinião; a priorização oficial é a regra de pontos.",
        {"id_aluno": "Identificador estável do aluno.",
         "ano": "Ano de referência (o mais recente da base).",
         "probabilidade_de_nao_voltar": "Probabilidade estimada pelo modelo, de 0 a 1.",
         "entre_os_20pct_de_maior_risco_no_modelo": "Verdadeiro se o aluno está entre os 20% de maior probabilidade.",
         "pontos_de_atencao": "Pontos da regra de priorização (0 a 7).",
         "prioridade_acompanhamento": "Prioridade pela regra de pontos: '1. Alta', '2. Média' ou '3. Baixa'."}),
}
if "DATABRICKS_RUNTIME_VERSION" in os.environ:
    texto_sql = lambda texto: texto.replace("\\", "\\\\").replace("'", "\\'")       # aspas simples dentro de um texto SQL
    for tabela, (comentario, colunas) in DOCUMENTACAO.items():
        spark.sql(f"COMMENT ON TABLE {tabela} IS '{texto_sql(comentario)}'")
        for coluna, descricao in colunas.items():
            spark.sql(f"ALTER TABLE {tabela} ALTER COLUMN {coluna} COMMENT '{texto_sql(descricao)}'")
    print("Tabelas e colunas do estudo de risco documentadas no Unity Catalog.")
