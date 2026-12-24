# Databricks notebook source
# MAGIC %md
# MAGIC # 09 · Dashboard AI/BI executivo
# MAGIC
# MAGIC Este notebook **cria (ou atualiza) e publica** o dashboard AI/BI do projeto pela API do Databricks. O painel fica definido em código: quem clonar o repositório e rodar o pipeline obtém o mesmo dashboard, sem montar nada à mão.
# MAGIC
# MAGIC **Como o painel conta a história** (a mesma ordem da missão do Datathon):
# MAGIC
# MAGIC | Página | Pergunta que responde | Conteúdo |
# MAGIC |---|---|---|
# MAGIC | 1. Visão geral | O que aconteceu? | KPIs do último ano contra o anterior, alunos, INDE, Pedras, indicadores e defasagem por ano |
# MAGIC | 2. Por quê | O que explica o resultado? | Engajamento x desempenho, Pedra e permanência; autoavaliação; notas por disciplina |
# MAGIC | 3. Onde agir | Quem precisa de atenção agora? | Prioridade de acompanhamento, validação da regra, sinais mais comuns e lista de alunos |
# MAGIC | 4. Efetividade | O programa está funcionando? | Os mesmos alunos de um ano para o outro, movimento de Pedra, permanência e coorte de 4 anos |
# MAGIC | 5. Qualidade dos dados | Posso confiar nos números? | Resultado das verificações de qualidade da camada Gold |
# MAGIC
# MAGIC **Filtros globais** (valem para todas as páginas): ano, fase, etapa de ensino, gênero, tipo de escola e Pedra.
# MAGIC
# MAGIC **Decisões de construção**
# MAGIC
# MAGIC * Os conjuntos de dados leem a camada Gold linha a linha e os gráficos agregam. Assim os filtros recalculam médias e percentuais corretamente.
# MAGIC * Os KPIs do topo mostram sempre o último ano contra o anterior e não mudam com o filtro de ano.
# MAGIC * Percentuais usam as mesmas regras da metric view `passos_gold.metricas_pede`.
# MAGIC * Cores: um tom de azul para série única; escala de azul do claro ao escuro para categorias ordenadas (Pedras); cada indicador com a mesma cor em todas as páginas; verde, amarelo e vermelho só para prioridade de acompanhamento; nunca dois eixos no mesmo gráfico. As combinações foram conferidas para leitura por pessoas com daltonismo.
# MAGIC * Fora do Databricks, o notebook só monta a definição, confere as consultas em um Spark local e grava `dashboards/painel_executivo.lvdash.json`.

# COMMAND ----------

import json
import os
import re

EM_DATABRICKS = "DATABRICKS_RUNTIME_VERSION" in os.environ
if EM_DATABRICKS:
    dbutils.widgets.text("catalogo", "workspace", "Catálogo do Unity Catalog")
    CATALOGO = dbutils.widgets.get("catalogo")
    spark.sql(f"USE CATALOG {CATALOGO}")
else:
    CATALOGO = "workspace"          # nome usado no arquivo exportado; as consultas locais rodam sem o prefixo

NOME_DASHBOARD = "Passos Mágicos - Painel executivo PEDE"
ANO_ATUAL = spark.sql("SELECT max(ano) FROM passos_gold.fato_aluno_ano").first()[0]
ANO_ANTERIOR = ANO_ATUAL - 1
print(f"Último ano da base: {ANO_ATUAL}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1. Conjuntos de dados
# MAGIC
# MAGIC Todos leem a camada Gold. As colunas de filtro têm o mesmo nome em todos os conjuntos, para que um filtro global alcance todas as páginas.

# COMMAND ----------

GOLD = "{cat}.passos_gold"

COLUNAS_DE_FILTRO = """
       CAST(f.ano AS STRING)                         AS ano,
       f.fase_harmonizada_nome                       AS fase,
       f.etapa_ensino                                AS etapa_ensino,
       f.genero                                      AS genero,
       coalesce(f.tipo_instituicao, 'Não informado') AS tipo_instituicao,
       CASE f.pedra WHEN 'Quartzo' THEN '1. Quartzo' WHEN 'Ágata' THEN '2. Ágata' WHEN 'Ametista' THEN '3. Ametista'
                    WHEN 'Topázio' THEN '4. Topázio' ELSE 'Sem Pedra (não avaliado)' END AS pedra"""

CONJUNTOS = {}

CONJUNTOS["alunos"] = ("Alunos por ano (todas as linhas)", f"""
SELECT f.id_aluno,{COLUNAS_DE_FILTRO},
       CASE WHEN f.avaliado THEN 1 ELSE 0 END AS avaliados_n,
       CASE WHEN f.avaliado THEN 0 ELSE 1 END AS sem_inde_n
FROM {GOLD}.fato_aluno_ano f
""")

CONJUNTOS["avaliados"] = ("Alunos avaliados (com INDE)", f"""
SELECT f.id_aluno,{COLUNAS_DE_FILTRO},
       f.inde, f.ida, f.ieg, f.iaa, f.ips, f.ipp, f.ipv,
       f.nota_matematica, f.nota_portugues, f.nota_ingles,
       f.faixa_ieg, f.nivel_defasagem_harmonizado,
       CASE WHEN f.nivel_defasagem = 'Em fase' THEN 1.0 ELSE 0.0 END             AS taxa_em_fase_oficial,
       CASE WHEN f.nivel_defasagem_harmonizado = 'Em fase' THEN 1.0 ELSE 0.0 END AS taxa_em_fase_comparavel,
       CASE WHEN f.pedra = 'Quartzo'  THEN 1.0 ELSE 0.0 END AS taxa_quartzo,
       CASE WHEN f.pedra = 'Ágata'    THEN 1.0 ELSE 0.0 END AS taxa_agata,
       CASE WHEN f.pedra = 'Ametista' THEN 1.0 ELSE 0.0 END AS taxa_ametista,
       CASE WHEN f.pedra = 'Topázio'  THEN 1.0 ELSE 0.0 END AS taxa_topazio,
       CASE WHEN f.perfil_autoavaliacao = 'Percepção próxima do desempenho'     THEN 1.0 ELSE 0.0 END AS taxa_percepcao_proxima,
       CASE WHEN f.perfil_autoavaliacao = 'Percepção muito acima do desempenho' THEN 1.0 ELSE 0.0 END AS taxa_percepcao_muito_acima,
       CASE WHEN f.perfil_autoavaliacao = 'Percepção abaixo do desempenho'      THEN 1.0 ELSE 0.0 END AS taxa_percepcao_abaixo,
       CASE WHEN f.perfil_autoavaliacao = 'Autoavaliação não respondida'        THEN 1.0 ELSE 0.0 END AS taxa_sem_autoavaliacao
FROM {GOLD}.fato_aluno_ano f
WHERE f.avaliado
""")

CONJUNTOS["historico"] = ("Histórico com resultado no ano seguinte (fases Alfa a 6)", f"""
SELECT f.id_aluno,{COLUNAS_DE_FILTRO},
       f.faixa_ieg, f.prioridade_acompanhamento AS prioridade,
       CASE WHEN f.presente_no_ano_seguinte THEN 1.0 ELSE 0.0 END AS taxa_permaneceu,
       CASE WHEN f.presente_no_ano_seguinte THEN 0.0 ELSE 1.0 END AS taxa_nao_voltou
FROM {GOLD}.fato_aluno_ano f
WHERE f.avaliado AND f.presente_no_ano_seguinte IS NOT NULL AND f.fase_harmonizada <= 6
""")

CONJUNTOS["ultimo_ano"] = ("Alunos avaliados no último ano, com prioridade de acompanhamento", f"""
SELECT f.id_aluno,{COLUNAS_DE_FILTRO},
       f.turma, f.prioridade_acompanhamento AS prioridade, CAST(f.pontos_de_atencao AS INT) AS pontos, f.sinais_de_atencao AS sinais,
       CASE WHEN f.ingressante_no_ano THEN 'Novato' ELSE 'Veterano' END AS tempo_de_casa,
       round(f.inde, 2) AS inde, round(f.ieg, 1) AS ieg, round(f.ida, 1) AS ida, round(f.ipv, 1) AS ipv,
       round(f.variacao_inde, 2) AS variacao_inde, f.defasagem_harmonizada AS defasagem,
       CASE WHEN f.prioridade_acompanhamento = '1. Alta'  THEN f.id_aluno END AS id_alta,
       CASE WHEN f.prioridade_acompanhamento = '2. Média' THEN f.id_aluno END AS id_media,
       CASE WHEN f.prioridade_acompanhamento = '3. Baixa' THEN f.id_aluno END AS id_baixa
FROM {GOLD}.fato_aluno_ano f
WHERE f.avaliado AND f.ano = (SELECT max(ano) FROM {GOLD}.fato_aluno_ano)
ORDER BY pontos DESC, inde ASC
""")

CONJUNTOS["sinais"] = ("Sinais de atenção dos alunos de prioridade Alta no último ano", f"""
SELECT f.id_aluno,{COLUNAS_DE_FILTRO},
       s.sinal
FROM {GOLD}.fato_aluno_ano f
LATERAL VIEW explode(split(f.sinais_de_atencao, ' · ')) s AS sinal
WHERE f.avaliado AND f.prioridade_acompanhamento = '1. Alta'
  AND f.ano = (SELECT max(ano) FROM {GOLD}.fato_aluno_ano)
""")

CONJUNTOS["kpis"] = ("KPIs: último ano contra o anterior", f"""
WITH m AS (SELECT max(ano) AS ano_atual FROM {GOLD}.fato_aluno_ano)
SELECT {COLUNAS_DE_FILTRO.strip()},
       CASE WHEN f.ano = m.ano_atual     THEN f.id_aluno END AS id_atual,
       CASE WHEN f.ano = m.ano_atual - 1 THEN f.id_aluno END AS id_anterior,
       CASE WHEN f.ano = m.ano_atual     THEN f.inde END     AS inde_atual,
       CASE WHEN f.ano = m.ano_atual - 1 THEN f.inde END     AS inde_anterior,
       CASE WHEN f.ano = m.ano_atual     AND f.avaliado THEN CASE WHEN f.nivel_defasagem_harmonizado = 'Em fase' THEN 1.0 ELSE 0.0 END END AS taxa_em_fase_atual,
       CASE WHEN f.ano = m.ano_atual - 1 AND f.avaliado THEN CASE WHEN f.nivel_defasagem_harmonizado = 'Em fase' THEN 1.0 ELSE 0.0 END END AS taxa_em_fase_anterior,
       CASE WHEN f.ano = m.ano_atual     AND f.avaliado THEN CASE WHEN f.pedra = 'Topázio' THEN 1.0 ELSE 0.0 END END AS taxa_topazio_atual,
       CASE WHEN f.ano = m.ano_atual - 1 AND f.avaliado THEN CASE WHEN f.pedra = 'Topázio' THEN 1.0 ELSE 0.0 END END AS taxa_topazio_anterior,
       CASE WHEN f.ano = m.ano_atual     AND f.avaliado THEN CASE WHEN f.prioridade_acompanhamento = '1. Alta' THEN 1.0 ELSE 0.0 END END AS taxa_alta_atual,
       CASE WHEN f.ano = m.ano_atual - 1 AND f.avaliado THEN CASE WHEN f.prioridade_acompanhamento = '1. Alta' THEN 1.0 ELSE 0.0 END END AS taxa_alta_anterior,
       CASE WHEN f.ano = m.ano_atual - 1 AND f.avaliado AND f.fase_harmonizada <= 6 AND f.presente_no_ano_seguinte IS NOT NULL
            THEN CASE WHEN f.presente_no_ano_seguinte THEN 1.0 ELSE 0.0 END END AS taxa_permanencia_recente,
       CASE WHEN f.ano = m.ano_atual - 2 AND f.avaliado AND f.fase_harmonizada <= 6 AND f.presente_no_ano_seguinte IS NOT NULL
            THEN CASE WHEN f.presente_no_ano_seguinte THEN 1.0 ELSE 0.0 END END AS taxa_permanencia_anterior
FROM {GOLD}.fato_aluno_ano f CROSS JOIN m
""")

CONJUNTOS["transicoes"] = ("Os mesmos alunos em dois anos seguidos", f"""
SELECT t.id_aluno,
       t.transicao,
       CAST(t.ano_destino AS STRING)                 AS ano,
       t.fase_harmonizada_nome_origem                AS fase,
       t.etapa_ensino_origem                         AS etapa_ensino,
       t.genero                                      AS genero,
       coalesce(t.tipo_instituicao, 'Não informado') AS tipo_instituicao,
       CASE t.pedra_origem WHEN 'Quartzo' THEN '1. Quartzo' WHEN 'Ágata' THEN '2. Ágata' WHEN 'Ametista' THEN '3. Ametista'
                           WHEN 'Topázio' THEN '4. Topázio' ELSE 'Sem Pedra (não avaliado)' END AS pedra,
       t.variacao_inde, t.variacao_ida, t.variacao_ieg, t.variacao_ips, t.variacao_ipp, t.variacao_ipv,
       CASE WHEN t.movimento_pedra = 'Subiu'   THEN 1.0 ELSE 0.0 END AS taxa_subiu,
       CASE WHEN t.movimento_pedra = 'Manteve' THEN 1.0 ELSE 0.0 END AS taxa_manteve,
       CASE WHEN t.movimento_pedra = 'Caiu'    THEN 1.0 ELSE 0.0 END AS taxa_caiu
FROM {GOLD}.fato_transicao_anual t
""")

CONJUNTOS["coorte"] = ("Coorte: alunos avaliados em todos os anos da base", f"""
SELECT f.id_aluno,
       CAST(f.ano AS STRING)                         AS ano,
       f.genero                                      AS genero,
       coalesce(f.tipo_instituicao, 'Não informado') AS tipo_instituicao,
       f.inde, f.ida, f.ieg,
       CASE WHEN f.nivel_defasagem_harmonizado = 'Em fase' THEN 1.0 ELSE 0.0 END AS taxa_em_fase_comparavel
FROM {GOLD}.fato_aluno_ano f
WHERE f.avaliado
  AND f.id_aluno IN (SELECT id_aluno FROM {GOLD}.fato_aluno_ano WHERE avaliado
                     GROUP BY id_aluno HAVING count(*) = (SELECT count(DISTINCT ano) FROM {GOLD}.fato_aluno_ano))
""")

CONJUNTOS["qualidade"] = ("Verificações de qualidade dos dados", f"""
SELECT q.id_verificacao, q.grupo, q.tabela, q.verificacao, q.resultado, q.valor_observado, q.valor_esperado, q.detalhe,
       CASE WHEN q.resultado = 'OK'     THEN q.id_verificacao END AS id_ok,
       CASE WHEN q.resultado = 'Alerta' THEN q.id_verificacao END AS id_alerta,
       CASE WHEN q.resultado = 'Falha'  THEN q.id_verificacao END AS id_falha
FROM {GOLD}.qualidade_dados q
ORDER BY q.id_verificacao
""")

CONJUNTOS["modelo"] = ("Regra de pontos x modelo estatístico (teste no último ano com resultado conhecido)", f"""
SELECT v.desfecho, v.abordagem, v.auc,
       v.taxa_nos_20pct_de_maior_risco AS pct_no_topo, v.captura_nos_20pct AS pct_capturado, v.taxa_geral_no_teste AS pct_geral
FROM {GOLD}.modelo_risco_validacao v
ORDER BY v.desfecho, v.auc DESC
""")

# Em quais conjuntos cada filtro global atua
FILTROS_GLOBAIS = [
    ("ano", "Ano", ["alunos", "avaliados", "historico", "transicoes", "coorte"]),
    ("fase", "Fase (escala comparável)", ["alunos", "avaliados", "historico", "ultimo_ano", "sinais", "kpis", "transicoes"]),
    ("etapa_ensino", "Etapa de ensino", ["alunos", "avaliados", "historico", "ultimo_ano", "sinais", "kpis", "transicoes"]),
    ("genero", "Gênero", ["alunos", "avaliados", "historico", "ultimo_ano", "sinais", "kpis", "transicoes", "coorte"]),
    ("tipo_instituicao", "Tipo de escola", ["alunos", "avaliados", "historico", "ultimo_ano", "sinais", "kpis", "transicoes", "coorte"]),
    ("pedra", "Pedra", ["alunos", "avaliados", "historico", "ultimo_ano", "sinais", "kpis", "transicoes"]),
]

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. Componentes visuais
# MAGIC
# MAGIC Funções pequenas que montam cada tipo de widget no formato dos dashboards AI/BI (`.lvdash.json`).

# COMMAND ----------

# Paleta do projeto
AZUL = "#257de0"                                                   # série única
CATEGORICA = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"]   # séries sem ordem (ordem fixa)
ORDINAL_4 = ["#84b9f3", "#338ced", "#1b64be", "#0e3d7e"]           # categorias ordenadas: Quartzo -> Topázio
CINZA = "#c2c2c2"                                                  # contexto / neutro
CINZA_ESCURO = "#666666"                                           # série de contexto em gráfico de linhas
# Cada indicador tem sempre a mesma cor, em qualquer página
COR = {"ida": CATEGORICA[0], "ieg": CATEGORICA[1], "iaa": CATEGORICA[2], "ips": CATEGORICA[3], "ipp": CATEGORICA[4], "ipv": CATEGORICA[5]}
PRIORIDADE = {"1. Alta": "#dc3c3d", "2. Média": "#fbb315", "3. Baixa": "#0aac23"}
MOVIMENTO = ["#257de0", "#c2c2c2", "#ec4647"]                      # subiu, manteve, caiu

FMT_INTEIRO = {"type": "number-plain", "abbreviation": "none", "decimalPlaces": {"type": "max", "places": 0}}
FMT_1 = {"type": "number-plain", "abbreviation": "none", "decimalPlaces": {"type": "exact", "places": 1}}
FMT_2 = {"type": "number-plain", "abbreviation": "none", "decimalPlaces": {"type": "exact", "places": 2}}
FMT_PCT = {"type": "number-percent", "decimalPlaces": {"type": "exact", "places": 1}}


def _consulta(conjunto, campos, desagregado=False):
    return [{"name": "main_query", "query": {"datasetName": conjunto, "disaggregated": desagregado,
                                             "fields": [{"name": n, "expression": e} for n, e in campos]}}]


def _moldura(titulo, descricao=None):
    moldura = {"showTitle": True, "title": titulo}
    if descricao:
        moldura.update({"showDescription": True, "description": descricao})
    return moldura


def texto(nome, markdown):
    return {"name": nome, "multilineTextboxSpec": {"lines": markdown.strip().splitlines(keepends=True)}}


def contador(nome, conjunto, titulo, expressao, formato, comparacao=None, descricao=None, rotulo_comparacao=None):
    campos = [("valor", expressao)]
    codificacao = {"value": {"fieldName": "valor", "displayName": titulo, "format": formato}}
    if comparacao:
        campos.append(("comparacao", comparacao))
        codificacao["target"] = {"fieldName": "comparacao", "displayName": rotulo_comparacao or f"Em {ANO_ANTERIOR}", "format": formato}
    return {"name": nome, "queries": _consulta(conjunto, campos),
            "spec": {"version": 2, "widgetType": "counter", "encodings": codificacao, "frame": _moldura(titulo, descricao)}}


def grafico(nome, conjunto, tipo, titulo, categoria, series, *, cores, eixo, formato=FMT_1, descricao=None,
            horizontal=False, agrupado=False, rotulos=True, cor_por=None):
    """Barras ou linhas.

    categoria = (campo, rótulo do eixo) · series = [(nome, expressão, rótulo)] · cor_por = (campo, rótulo, {valor: cor})
    Com várias séries, cada uma é uma medida; com `cor_por`, uma medida é quebrada por um campo de categoria.
    """
    campos = [(categoria[0], f"`{categoria[0]}`")] + [(n, e) for n, e, _ in series]
    escala_categoria = {"type": "categorical", "sort": {"by": "x-reversed"}} if horizontal else {"type": "categorical"}   # barras deitadas: maior valor no topo
    eixo_categoria = {"fieldName": categoria[0], "displayName": categoria[1], "scale": escala_categoria, "axis": {"title": categoria[1]}}
    if len(series) == 1:
        eixo_valor = {"fieldName": series[0][0], "displayName": series[0][2], "scale": {"type": "quantitative"}, "format": formato, "axis": {"title": eixo}}
    else:
        eixo_valor = {"scale": {"type": "quantitative"}, "format": formato, "axis": {"title": eixo},
                      "fields": [{"fieldName": n, "displayName": r} for n, _, r in series]}
    if tipo == "line":
        eixo_categoria["axis"]["labelAngle"] = 0          # anos escritos na horizontal
    codificacao = {"y": eixo_categoria, "x": eixo_valor} if horizontal else {"x": eixo_categoria, "y": eixo_valor}
    codificacao["label"] = {"show": rotulos}
    marca = {"colors": cores}
    if agrupado:
        marca["layout"] = "group"
    if cor_por:
        campos.append((cor_por[0], f"`{cor_por[0]}`"))
        codificacao["color"] = {"fieldName": cor_por[0], "displayName": cor_por[1],
                                "scale": {"type": "categorical", "mappings": [{"value": v, "color": c} for v, c in cor_por[2].items()]}}
    return {"name": nome, "queries": _consulta(conjunto, campos),
            "spec": {"version": 3, "widgetType": tipo, "encodings": codificacao, "mark": marca, "frame": _moldura(titulo, descricao)}}


def dispersao(nome, conjunto, titulo, x, y, descricao=None):
    return {"name": nome, "queries": _consulta(conjunto, [(x[0], f"`{x[0]}`"), (y[0], f"`{y[0]}`")], desagregado=True),
            "spec": {"version": 3, "widgetType": "scatter", "mark": {"colors": [AZUL]}, "frame": _moldura(titulo, descricao), "encodings": {
                "x": {"fieldName": x[0], "displayName": x[1], "scale": {"type": "quantitative"}, "axis": {"title": x[1]}},
                "y": {"fieldName": y[0], "displayName": y[1], "scale": {"type": "quantitative"}, "axis": {"title": y[1]}}}}}


def mapa_de_calor(nome, conjunto, titulo, x, y, valor, descricao=None):
    return {"name": nome, "queries": _consulta(conjunto, [(x[0], f"`{x[0]}`"), (y[0], f"`{y[0]}`"), ("valor", valor[0])]),
            "spec": {"version": 3, "widgetType": "heatmap", "frame": _moldura(titulo, descricao), "encodings": {
                "x": {"fieldName": x[0], "displayName": x[1], "scale": {"type": "categorical"}, "axis": {"title": x[1]}},
                "y": {"fieldName": y[0], "displayName": y[1], "scale": {"type": "categorical"}, "axis": {"title": y[1]}},
                "color": {"fieldName": "valor", "displayName": valor[1], "scale": {"type": "quantitative"}, "format": FMT_1},
                "label": {"show": True}}}}


def tabela_cruzada(nome, conjunto, titulo, linha, coluna, valor, descricao=None):
    return {"name": nome, "queries": _consulta(conjunto, [(linha[0], f"`{linha[0]}`"), (coluna[0], f"`{coluna[0]}`"), ("valor", valor[0])]),
            "spec": {"version": 3, "widgetType": "pivot", "frame": _moldura(titulo, descricao), "encodings": {
                "rows": [{"fieldName": linha[0], "displayName": linha[1]}], "columns": [{"fieldName": coluna[0], "displayName": coluna[1]}],
                "cell": {"type": "multi-cell", "fields": [{"fieldName": "valor", "cellType": "text", "displayName": valor[1]}]}}}}


def tabela(nome, conjunto, titulo, colunas, descricao=None):
    """colunas = [(campo, rótulo)] · mostra as linhas do conjunto, na ordem da consulta."""
    return {"name": nome, "queries": _consulta(conjunto, [(c, f"`{c}`") for c, _ in colunas], desagregado=True),
            "spec": {"version": 2, "widgetType": "table", "frame": _moldura(titulo, descricao),
                     "encodings": {"columns": [{"fieldName": c, "displayName": r} for c, r in colunas]}}}


def filtro(nome, campo, titulo, conjuntos):
    consultas, campos = [], []
    for conjunto in conjuntos:
        nome_consulta = f"filtro_{conjunto}_{campo}"
        consultas.append({"name": nome_consulta, "query": {"datasetName": conjunto, "disaggregated": False, "fields": [
            {"name": campo, "expression": f"`{campo}`"},
            {"name": f"{campo}_associativity", "expression": "COUNT_IF(`associative_filter_predicate_group`)"}]}})
        campos.append({"fieldName": campo, "displayName": titulo, "queryName": nome_consulta})
    return {"name": nome, "queries": consultas,
            "spec": {"version": 2, "widgetType": "filter-multi-select", "encodings": {"fields": campos}, "frame": _moldura(titulo)}}


def pagina(nome, titulo, itens, tipo=None):
    """itens = [(widget, x, y, largura, altura)] em uma grade de 6 colunas."""
    definicao = {"name": nome, "displayName": titulo,
                 "layout": [{"widget": w, "position": {"x": x, "y": y, "width": larg, "height": alt}} for w, x, y, larg, alt in itens]}
    if tipo:
        definicao["pageType"] = tipo
    return definicao

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. Páginas

# COMMAND ----------

ANO = ("ano", "Ano")
PEDRAS = [("quartzo", "AVG(`taxa_quartzo`)", "Quartzo"), ("agata", "AVG(`taxa_agata`)", "Ágata"),
          ("ametista", "AVG(`taxa_ametista`)", "Ametista"), ("topazio", "AVG(`taxa_topazio`)", "Topázio")]

# ---------------------------------------------------------------- 1. Visão geral
visao_geral = pagina("visao_geral", "1. Visão geral", [
    (texto("vg_titulo", f"""
# Passos Mágicos · Painel executivo PEDE
**O que aconteceu, por quê, onde agir e como acompanhar.** Base PEDE de 2022 a {ANO_ATUAL}, uma linha por aluno e ano. Os números grandes mostram {ANO_ATUAL}; logo abaixo de cada um está o valor de {ANO_ANTERIOR}. Use os filtros à esquerda para olhar uma fase, um gênero ou um tipo de escola.
"""), 0, 0, 6, 2),
    (contador("vg_k_alunos", "kpis", f"Alunos na base em {ANO_ATUAL}", "COUNT(DISTINCT `id_atual`)", FMT_INTEIRO, "COUNT(DISTINCT `id_anterior`)"), 0, 2, 1, 2),
    (contador("vg_k_inde", "kpis", "INDE médio", "AVG(`inde_atual`)", FMT_2, "AVG(`inde_anterior`)"), 1, 2, 1, 2),
    (contador("vg_k_fase", "kpis", "Alunos em fase", "AVG(`taxa_em_fase_atual`)", FMT_PCT, "AVG(`taxa_em_fase_anterior`)",
              "Avaliados, régua comparável"), 2, 2, 1, 2),
    (contador("vg_k_topazio", "kpis", "Na Pedra Topázio", "AVG(`taxa_topazio_atual`)", FMT_PCT, "AVG(`taxa_topazio_anterior`)"), 3, 2, 1, 2),
    (contador("vg_k_alta", "kpis", "Em prioridade Alta", "AVG(`taxa_alta_atual`)", FMT_PCT, "AVG(`taxa_alta_anterior`)",
              "Precisam de acompanhamento"), 4, 2, 1, 2),
    (contador("vg_k_perm", "kpis", f"Permanência {ANO_ANTERIOR} → {ANO_ATUAL}", "AVG(`taxa_permanencia_recente`)", FMT_PCT, "AVG(`taxa_permanencia_anterior`)",
              "Fases Alfa a 6", rotulo_comparacao=f"{ANO_ANTERIOR - 1} → {ANO_ANTERIOR}"), 5, 2, 1, 2),
    (grafico("vg_alunos", "alunos", "bar", "Alunos na base por ano", ANO,
             [("avaliados", "SUM(`avaliados_n`)", "Avaliados (com INDE)"), ("sem_inde", "SUM(`sem_inde_n`)", "Sem INDE no ano")],
             cores=[AZUL, CINZA], eixo="Alunos", formato=FMT_INTEIRO,
             descricao="Sem INDE: universitários, formados e alunos ainda não avaliados."), 0, 4, 3, 6),
    (grafico("vg_inde", "avaliados", "line", "INDE médio por ano", ANO, [("inde", "AVG(`inde`)", "INDE médio")],
             cores=[AZUL], eixo="INDE médio (0 a 10)", formato=FMT_2,
             descricao="A média subiu até 2024 e ficou estável. O grupo de alunos muda a cada ano: veja a página 4."), 3, 4, 3, 6),
    (grafico("vg_pedras", "avaliados", "bar", "Pedras por ano", ANO, PEDRAS, cores=ORDINAL_4, eixo="Parcela dos alunos avaliados", formato=FMT_PCT,
             descricao="Da menor para a maior faixa de INDE: Quartzo, Ágata, Ametista, Topázio."), 0, 10, 3, 6),
    (grafico("vg_indicadores", "avaliados", "line", "Indicadores médios por ano", ANO,
             [(i, f"AVG(`{i}`)", i.upper()) for i in COR],
             cores=list(COR.values()), eixo="Média (0 a 10)", rotulos=False,
             descricao="IPP não existe em 2022. A queda do IPS em 2023 coincide com mudança no instrumento."), 3, 10, 3, 6),
    (grafico("vg_defasagem", "avaliados", "line", "Alunos em fase: régua oficial e régua comparável", ANO,
             [("oficial", "AVG(`taxa_em_fase_oficial`)", "Régua oficial do ano"), ("comparavel", "AVG(`taxa_em_fase_comparavel`)", "Régua comparável (até 2024)")],
             cores=CATEGORICA[:2], eixo="Parcela dos alunos avaliados", formato=FMT_PCT,
             descricao=f"Em {ANO_ATUAL} as fases foram reorganizadas e a régua oficial ficou mais exigente. A régua comparável mostra a evolução real."), 0, 16, 3, 6),
    (tabela_cruzada("vg_inde_fase", "avaliados", "INDE médio por fase e ano", ("fase", "Fase"), ANO, ("AVG(`inde`)", "INDE médio"),
                    "Fases na escala usada até 2024."), 3, 16, 3, 6),
])

# ---------------------------------------------------------------- 2. Por quê
FAIXA_IEG = ("faixa_ieg", "Faixa de engajamento (IEG)")
por_que = pagina("por_que", "2. Por quê", [
    (texto("pq_titulo", """
## O que explica o resultado
**Engajamento é o indicador que mais acompanha desempenho, Pedra e permanência.** Já a autoavaliação quase não acompanha o desempenho, e o indicador psicossocial não antecipa mudanças.
"""), 0, 0, 6, 2),
    (grafico("pq_ida_ieg", "avaliados", "bar", "Desempenho (IDA) por faixa de engajamento", FAIXA_IEG, [("ida", "AVG(`ida`)", "IDA médio")],
             cores=[AZUL], eixo="IDA médio (0 a 10)"), 0, 2, 2, 6),
    (grafico("pq_pedra_ieg", "avaliados", "bar", "Pedras por faixa de engajamento", FAIXA_IEG, PEDRAS, cores=ORDINAL_4,
             eixo="Parcela dos alunos", formato=FMT_PCT), 2, 2, 2, 6),
    (grafico("pq_perm_ieg", "historico", "bar", "Permanência no ano seguinte por faixa de engajamento", FAIXA_IEG,
             [("permaneceu", "AVG(`taxa_permaneceu`)", "Permaneceram")], cores=[AZUL], eixo="Parcela que continuou no programa", formato=FMT_PCT,
             descricao="Alunos avaliados das fases Alfa a 6, 2022 a 2024."), 4, 2, 2, 6),
    (mapa_de_calor("pq_ida_fase", "avaliados", "Desempenho (IDA) por fase e ano", ANO, ("fase", "Fase"), ("AVG(`ida`)", "IDA médio"),
                   "Quanto mais escuro, maior o IDA médio."), 0, 8, 3, 7),
    (grafico("pq_notas", "avaliados", "line", "Notas médias por disciplina", ANO,
             [("mat", "AVG(`nota_matematica`)", "Matemática"), ("por", "AVG(`nota_portugues`)", "Português"), ("ing", "AVG(`nota_ingles`)", "Inglês")],
             cores=CATEGORICA[:3], eixo="Nota média (0 a 10)",
             descricao="Inglês só é avaliado em parte das fases."), 3, 8, 3, 7),
    (grafico("pq_autoavaliacao", "avaliados", "bar", "Autoavaliação comparada ao desempenho", ANO,
             [("proxima", "AVG(`taxa_percepcao_proxima`)", "Próxima do desempenho"), ("acima", "AVG(`taxa_percepcao_muito_acima`)", "Muito acima do desempenho"),
              ("abaixo", "AVG(`taxa_percepcao_abaixo`)", "Abaixo do desempenho"), ("sem", "AVG(`taxa_sem_autoavaliacao`)", "Não respondeu")],
             cores=[CATEGORICA[0], CATEGORICA[1], CATEGORICA[2], CINZA], eixo="Parcela dos alunos avaliados", formato=FMT_PCT,
             descricao="Muito acima: autoavaliação (IAA) pelo menos 3 pontos maior que o desempenho (IDA)."), 0, 15, 3, 6),
    (dispersao("pq_ipp_ipv", "avaliados", "Avaliação psicopedagógica (IPP) e ponto de virada (IPV)", ("ipp", "IPP"), ("ipv", "IPV"),
               "Cada ponto é um aluno em um ano. As duas notas vêm do mesmo conselho e andam cada vez mais juntas."), 3, 15, 3, 6),
])

# ---------------------------------------------------------------- 3. Onde agir
onde_agir = pagina("onde_agir", "3. Onde agir", [
    (texto("oa_titulo", f"""
## Onde agir: prioridade de acompanhamento em {ANO_ATUAL}
Cada aluno recebe de 0 a 7 pontos por cinco sinais: engajamento baixo (até 3 pontos), desempenho abaixo de 5, ponto de virada abaixo de 6,5, defasagem de 2 fases ou mais e queda de 0,5 ponto no INDE. **Alta = 4 pontos ou mais · Média = 2 ou 3 · Baixa = 0 ou 1.**
"""), 0, 0, 6, 2),
    (contador("oa_k_alta", "ultimo_ano", "Prioridade Alta", "COUNT(DISTINCT `id_alta`)", FMT_INTEIRO, descricao="Acompanhar primeiro"), 0, 2, 2, 2),
    (contador("oa_k_media", "ultimo_ano", "Prioridade Média", "COUNT(DISTINCT `id_media`)", FMT_INTEIRO, descricao="Observar"), 2, 2, 2, 2),
    (contador("oa_k_baixa", "ultimo_ano", "Prioridade Baixa", "COUNT(DISTINCT `id_baixa`)", FMT_INTEIRO, descricao="Rotina normal"), 4, 2, 2, 2),
    (grafico("oa_fase", "ultimo_ano", "bar", f"Alunos por fase e prioridade em {ANO_ATUAL}", ("fase", "Fase"),
             [("alunos", "COUNT(DISTINCT `id_aluno`)", "Alunos")], cores=list(PRIORIDADE.values()), eixo="Alunos", formato=FMT_INTEIRO,
             cor_por=("prioridade", "Prioridade", PRIORIDADE)), 0, 4, 3, 6),
    (grafico("oa_validacao", "historico", "bar", "A regra funciona? Quem não voltou no ano seguinte", ("prioridade", "Prioridade no ano"),
             [("nao_voltou", "AVG(`taxa_nao_voltou`)", "Não voltaram")], cores=[AZUL], eixo="Parcela que não voltou no ano seguinte", formato=FMT_PCT,
             descricao="Histórico de 2022 a 2024, fases Alfa a 6. Quanto maior a prioridade, mais alunos deixaram a base."), 3, 4, 3, 6),
    (grafico("oa_sinais", "sinais", "bar", "Sinais mais frequentes entre os alunos de prioridade Alta", ("sinal", "Sinal de atenção"),
             [("alunos", "COUNT(DISTINCT `id_aluno`)", "Alunos")], cores=[AZUL], eixo="Alunos", formato=FMT_INTEIRO, horizontal=True), 0, 10, 3, 7),
    (tabela("oa_modelo", "modelo", "Regra de pontos comparada a um modelo estatístico",
            [("desfecho", "Desfecho"), ("abordagem", "Abordagem"), ("auc", "AUC"), ("pct_no_topo", "% com o desfecho nos 20% de maior risco"),
             ("pct_capturado", "% dos desfechos capturados"), ("pct_geral", "% geral")],
            "AUC: 0,5 = acaso; 1,0 = perfeito. O modelo ganha pouco da regra, que é mais simples de explicar."), 3, 10, 3, 7),
    (tabela("oa_lista", "ultimo_ano", f"Lista de acompanhamento de {ANO_ATUAL} (ordenada por pontos)",
            [("id_aluno", "Aluno"), ("fase", "Fase"), ("turma", "Turma"), ("tempo_de_casa", "Tempo de casa"), ("prioridade", "Prioridade"), ("pontos", "Pontos"),
             ("ieg", "IEG"), ("ida", "IDA"), ("ipv", "IPV"), ("inde", "INDE"), ("variacao_inde", "Variação do INDE"), ("sinais", "Sinais de atenção")],
            "Identificadores pseudonimizados. Filtre por fase à esquerda para montar a lista de cada equipe."), 0, 17, 6, 9),
])

# ---------------------------------------------------------------- 4. Efetividade
TRANSICAO = ("transicao", "De um ano para o outro")
efetividade = pagina("efetividade", "4. Efetividade", [
    (texto("ef_titulo", """
## O programa está funcionando?
Para responder, olhamos **os mesmos alunos** em dois anos seguidos, e não a média geral, que muda com quem entra e quem sai. **Cuidados:** não há grupo de comparação fora do programa; quem vai mal tende a sair, o que melhora a média de quem fica; e notas muito altas ou baixas tendem a voltar para perto da média no ano seguinte.
"""), 0, 0, 6, 2),
    (grafico("ef_inde", "transicoes", "bar", "Os mesmos alunos: variação média do INDE", TRANSICAO, [("inde", "AVG(`variacao_inde`)", "Variação do INDE")],
             cores=[AZUL], eixo="Variação média do INDE (pontos)", formato=FMT_2,
             descricao="Abaixo de zero: os alunos que continuaram tiveram INDE menor no ano seguinte."), 0, 2, 3, 6),
    (grafico("ef_pedra", "transicoes", "bar", "Os mesmos alunos: movimento de Pedra", TRANSICAO,
             [("subiu", "AVG(`taxa_subiu`)", "Subiu de Pedra"), ("manteve", "AVG(`taxa_manteve`)", "Manteve"), ("caiu", "AVG(`taxa_caiu`)", "Caiu de Pedra")],
             cores=MOVIMENTO, eixo="Parcela dos alunos", formato=FMT_PCT), 3, 2, 3, 6),
    (grafico("ef_indicadores", "transicoes", "bar", "Os mesmos alunos: variação média por indicador", TRANSICAO,
             [(i, f"AVG(`variacao_{i}`)", i.upper()) for i in ("ieg", "ida", "ipp", "ipv")],      # nesta ordem, cores vizinhas ficam bem distintas
             cores=[COR[i] for i in ("ieg", "ida", "ipp", "ipv")], eixo="Variação média (pontos)", formato=FMT_2, agrupado=True, rotulos=False,
             descricao="IPP não existe em 2022. O IPS fica de fora: o instrumento mudou em 2023 e a variação não é comparável."), 0, 8, 3, 6),
    (grafico("ef_perm_pedra", "historico", "bar", "Permanência no ano seguinte por Pedra", ("pedra", "Pedra no ano"),
             [("permaneceu", "AVG(`taxa_permaneceu`)", "Permaneceram")], cores=[AZUL], eixo="Parcela que continuou no programa", formato=FMT_PCT,
             descricao="Alunos avaliados das fases Alfa a 6, 2022 a 2024."), 3, 8, 3, 6),
    (grafico("ef_coorte_fase", "coorte", "line", "Coorte de todos os anos: alunos em fase", ANO,
             [("em_fase", "AVG(`taxa_em_fase_comparavel`)", "Em fase (régua comparável)")], cores=[AZUL], eixo="Parcela dos alunos", formato=FMT_PCT,
             descricao="Só alunos avaliados em todos os anos da base. É o ganho mais claro do programa."), 0, 14, 3, 6),
    (grafico("ef_coorte_inde", "coorte", "line", "Coorte de todos os anos: IDA, IEG e INDE", ANO,
             [("ida", "AVG(`ida`)", "IDA"), ("ieg", "AVG(`ieg`)", "IEG"), ("inde", "AVG(`inde`)", "INDE (índice geral)")],
             cores=[COR["ida"], COR["ieg"], CINZA_ESCURO], eixo="Média (0 a 10)", formato=FMT_2,
             descricao="O mesmo grupo de alunos ao longo dos anos: o índice geral fica estável, o desempenho cai."), 3, 14, 3, 6),
])

# ---------------------------------------------------------------- 5. Qualidade dos dados
qualidade = pagina("qualidade", "5. Qualidade dos dados", [
    (texto("qd_titulo", """
## Posso confiar nos números?
A cada execução, o pipeline roda verificações sobre a camada Gold: reconciliação com a planilha de origem, chaves, domínios, regras de negócio e consistência entre anos. **OK** = passou · **Alerta** = limitação conhecida e documentada · **Falha** = precisa de correção antes de usar.
"""), 0, 0, 6, 2),
    (contador("qd_ok", "qualidade", "Verificações OK", "COUNT(DISTINCT `id_ok`)", FMT_INTEIRO), 0, 2, 2, 2),
    (contador("qd_alerta", "qualidade", "Alertas (limitações conhecidas)", "COUNT(DISTINCT `id_alerta`)", FMT_INTEIRO), 2, 2, 2, 2),
    (contador("qd_falha", "qualidade", "Falhas", "COUNT(DISTINCT `id_falha`)", FMT_INTEIRO), 4, 2, 2, 2),
    (tabela("qd_lista", "qualidade", "Verificações de qualidade",
            [("id_verificacao", "Id"), ("grupo", "Grupo"), ("tabela", "Tabela"), ("verificacao", "O que é verificado"), ("resultado", "Resultado"),
             ("valor_observado", "Observado"), ("valor_esperado", "Esperado"), ("detalhe", "Detalhe")]), 0, 4, 6, 12),
])

filtros = pagina("filtros_globais", "Filtros globais",
                 [(filtro(f"fg_{campo}", campo, titulo, conjuntos), 0, i, 2, 1) for i, (campo, titulo, conjuntos) in enumerate(FILTROS_GLOBAIS)],
                 tipo="PAGE_TYPE_GLOBAL_FILTERS")

PAGINAS = [visao_geral, por_que, onde_agir, efetividade, qualidade, filtros]


def montar_painel(catalogo):
    return {"datasets": [{"name": nome, "displayName": titulo, "query": sql.strip().format(cat=catalogo)} for nome, (titulo, sql) in CONJUNTOS.items()],
            "pages": PAGINAS}


PAINEL = montar_painel(CATALOGO)
print(f"{len(PAINEL['datasets'])} conjuntos de dados · {len(PAGINAS)} páginas · {sum(len(p['layout']) for p in PAGINAS)} widgets")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 4. Conferência da definição
# MAGIC
# MAGIC Antes de publicar, o notebook roda cada consulta e confere se todos os campos usados nos widgets existem no conjunto de dados correspondente.

# COMMAND ----------

def conferir_painel():
    colunas = {}
    for nome, (_, sql) in CONJUNTOS.items():
        consulta = sql.strip().format(cat=CATALOGO) if EM_DATABRICKS else sql.strip().replace("{cat}.", "")
        df = spark.sql(consulta)
        colunas[nome] = set(df.columns)
        print(f"  {nome:<11} {df.count():>6} linhas · {len(df.columns)} colunas")
    nomes, problemas = set(), []
    for pag in PAGINAS:
        for item in pag["layout"]:
            w = item["widget"]
            if w["name"] in nomes:
                problemas.append(f"nome de widget repetido: {w['name']}")
            nomes.add(w["name"])
            pos = item["position"]
            if pos["x"] + pos["width"] > 6:
                problemas.append(f"{w['name']}: passa da grade de 6 colunas")
            for q in w.get("queries", []):
                conjunto = q["query"]["datasetName"]
                for campo in q["query"]["fields"]:
                    for usado in re.findall(r"`([^`]+)`", campo["expression"]):
                        if usado not in colunas[conjunto] and usado not in ("*", "associative_filter_predicate_group"):
                            problemas.append(f"{w['name']}: campo `{usado}` não existe em {conjunto}")
    assert not problemas, "\n".join(problemas)
    print(f"Definição conferida: {len(nomes)} widgets, nenhum campo inexistente.")


conferir_painel()

# COMMAND ----------

# MAGIC %md
# MAGIC ## 5. Criação, atualização e publicação
# MAGIC
# MAGIC * Se já existe um dashboard com este nome, ele é atualizado; senão, é criado na pasta do projeto.
# MAGIC * A publicação usa credenciais incorporadas: quem recebe o link vê os dados com a permissão de quem publicou.
# MAGIC * O Genie do painel é ligado ao agente configurado no notebook 08 (quando ele já existe).

# COMMAND ----------

if EM_DATABRICKS:
    from databricks.sdk import WorkspaceClient

    w = WorkspaceClient()
    usuario = w.current_user.me().user_name
    pasta = f"/Users/{usuario}/datathon-passos-magicos"
    w.workspace.mkdirs(pasta)                      # pasta do workspace onde o produto fica (criada se não existir)
    armazem = next(iter(w.warehouses.list())).id

    existentes = w.api_client.do("GET", "/api/2.0/lakeview/dashboards", query={"page_size": 200}).get("dashboards", [])
    atual = next((d for d in existentes if d.get("display_name") == NOME_DASHBOARD and d.get("lifecycle_state", "ACTIVE") == "ACTIVE"), None)

    # Liga o Genie do painel ao agente do projeto, se ele já foi criado (notebook 08)
    espacos = w.api_client.do("GET", "/api/2.0/genie/spaces", query={"page_size": 100}).get("spaces", [])
    agente = next((e for e in espacos if e.get("title") == "Passos Mágicos · Analista de dados PEDE"), None)
    if agente:
        PAINEL["uiSettings"] = {"genieSpace": {"isEnabled": True, "overrideId": agente["space_id"], "enablementMode": "ENABLED"}}

    corpo = {"display_name": NOME_DASHBOARD, "warehouse_id": armazem, "serialized_dashboard": json.dumps(PAINEL, ensure_ascii=False)}
    if atual:
        resposta = w.api_client.do("PATCH", f"/api/2.0/lakeview/dashboards/{atual['dashboard_id']}", body=corpo)
    else:
        resposta = w.api_client.do("POST", "/api/2.0/lakeview/dashboards", body={**corpo, "parent_path": pasta})
    id_dashboard = resposta["dashboard_id"]
    gravado = json.loads(resposta.get("serialized_dashboard", "{}"))
    print("Configuração do Genie gravada no painel:", gravado.get("uiSettings", {}).get("genieSpace"))
    w.api_client.do("POST", f"/api/2.0/lakeview/dashboards/{id_dashboard}/published", body={"embed_credentials": True, "warehouse_id": armazem})

    url_base = f"{w.config.host}/dashboardsv3/{id_dashboard}"
    print(("Atualizado" if atual else "Criado") + f" e publicado: {NOME_DASHBOARD}")
    print("Rascunho :", url_base)
    print("Publicado:", f"{url_base}/published")
    print("Genie ligado ao agente do projeto:", "sim" if agente else "ainda não (rode o notebook 08 e depois este de novo)")

    spark.sql("""CREATE TABLE IF NOT EXISTS passos_gold.registro_entregas (
                   entrega STRING COMMENT 'Tipo de produto publicado: dashboard ou agente_genie.',
                   nome STRING COMMENT 'Nome do produto no workspace.',
                   identificador STRING COMMENT 'Identificador do produto no Databricks.',
                   url STRING COMMENT 'Endereço para abrir o produto.',
                   observacao STRING COMMENT 'Detalhes da última publicação.',
                   atualizado_em TIMESTAMP COMMENT 'Momento da última publicação (UTC).')
                 COMMENT 'Endereços dos produtos publicados pelo pipeline (dashboard e agente Genie). Grão: uma linha por entrega.'""")
    spark.sql("DELETE FROM passos_gold.registro_entregas WHERE entrega = 'dashboard'")
    observacao = f"Genie do painel: {json.dumps(gravado.get('uiSettings', {}).get('genieSpace'), ensure_ascii=False)}"
    spark.createDataFrame([("dashboard", NOME_DASHBOARD, id_dashboard, f"{url_base}/published", observacao)], "entrega string, nome string, identificador string, url string, observacao string") \
         .selectExpr("*", "current_timestamp() AS atualizado_em").write.mode("append").saveAsTable("passos_gold.registro_entregas")
else:
    raiz = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    destino = os.path.join(raiz, "dashboards", "painel_executivo.lvdash.json")
    with open(destino, "w", encoding="utf-8") as arquivo:
        json.dump(PAINEL, arquivo, ensure_ascii=False, indent=2)
    print("Definição gravada em", destino)
