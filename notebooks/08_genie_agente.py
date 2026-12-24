# Databricks notebook source
# MAGIC %md
# MAGIC # 08 · Agente Genie: o analista de dados conversacional
# MAGIC
# MAGIC Este notebook **cria (ou atualiza) o agente Genie** do projeto pela API do Databricks. Toda a configuração fica em código e versionada:
# MAGIC
# MAGIC | O que o enunciado pede | Onde está |
# MAGIC |---|---|
# MAGIC | Contexto de negócio e semântica documentados | Seção 2 (instruções gerais), comentários das tabelas e colunas no Unity Catalog (notebook 05) |
# MAGIC | Regras de cálculo e métricas | Seção 3 (medidas, filtros e dimensões em SQL) e metric view `passos_gold.metricas_pede` |
# MAGIC | Níveis de agregação e relacionamento entre tabelas | Seção 2 (instruções) e seção 3 (junções) |
# MAGIC | Limites de interpretação | Seção 2 (instruções) |
# MAGIC | Perguntas de negócio sugeridas | Seção 4 |
# MAGIC | Consultas de exemplo validadas | Seção 5 |
# MAGIC | Perguntas de validação com SQL de referência | Seção 6 (viram os *benchmarks* do agente e são executadas no notebook 10) |
# MAGIC
# MAGIC **Por que o agente vem antes do dashboard?** Para que o painel (notebook 09) já seja publicado com o botão do Genie apontando para este agente, e não para um agente genérico.
# MAGIC
# MAGIC Fora do Databricks, o notebook confere todas as consultas em um Spark local e grava a configuração em `genie/`.

# COMMAND ----------

import hashlib
import json
import os

EM_DATABRICKS = "DATABRICKS_RUNTIME_VERSION" in os.environ
if EM_DATABRICKS:
    dbutils.widgets.text("catalogo", "workspace", "Catálogo do Unity Catalog")
    CATALOGO = dbutils.widgets.get("catalogo")
    spark.sql(f"USE CATALOG {CATALOGO}")
else:
    CATALOGO = "workspace"

GOLD = f"{CATALOGO}.passos_gold"
NOME_AGENTE = "Passos Mágicos · Analista de dados PEDE"
DESCRICAO_AGENTE = (
    "Analista de dados conversacional da Associação Passos Mágicos. Responde perguntas sobre a base PEDE de 2022 a 2025: "
    "desempenho, engajamento, defasagem, Pedras, permanência e prioridade de acompanhamento. "
    "Dados pseudonimizados, uma linha por aluno e ano. Camada Gold do Unity Catalog."
)


def novo_id(*partes):
    """Identificador estável (32 caracteres hexadecimais) a partir do conteúdo: a mesma pergunta gera sempre o mesmo id."""
    return hashlib.md5("|".join(partes).encode("utf-8")).hexdigest()


def linhas(texto):
    return texto.strip().splitlines(keepends=True)

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1. Dados que o agente enxerga
# MAGIC
# MAGIC Poucas tabelas, bem descritas. O agente lê os comentários de tabela e de coluna gravados no Unity Catalog pelo notebook 05; aqui entram só os complementos: sinônimos usados por quem pergunta, colunas de categoria (para o Genie reconhecer valores como "Topázio" ou "Alta") e colunas técnicas escondidas.

# COMMAND ----------

TABELAS = {
    "fato_aluno_ano": "Tabela principal. Uma linha por aluno e ano (2022 a 2025), com indicadores, fase, defasagem, Pedra, variação em relação ao ano anterior, permanência no ano seguinte e prioridade de acompanhamento. Use esta tabela para quase todas as perguntas.",
    "fato_transicao_anual": "Uma linha por aluno e par de anos seguidos em que ele foi avaliado nos dois (2022→2023, 2023→2024, 2024→2025), com valores de origem, destino e variação de cada indicador. Use para perguntas sobre a evolução dos MESMOS alunos.",
    "dim_aluno": "Uma linha por aluno: gênero, ano de ingresso, anos em que aparece na base, primeira e última Pedra e trajetória. Use para perfil e trajetória de alunos.",
    "dim_fase": "Descrição das fases: ano escolar, idade ideal, fase na escala comparável e fórmula do INDE. A estrutura de fases mudou em 2025.",
    "dim_indicador": "Dicionário dos indicadores: o que cada um mede, como é calculado, peso no INDE, anos disponíveis e cuidados de interpretação.",
    "qualidade_dados": "Resultado das verificações de qualidade dos dados (OK, Alerta ou Falha), com as limitações conhecidas da base.",
}
VISOES_DE_METRICAS = {
    "metricas_pede": "Métricas oficiais do projeto (INDE médio, % em fase, % Topázio, permanência, % em prioridade Alta etc.). Consulte com MEASURE(nome_da_medida) e GROUP BY nas dimensões.",
}

# coluna -> (sinônimos, é categoria?)
COLUNAS = {
    "fato_aluno_ano": {
        "id_aluno": (["aluno", "estudante", "RA", "matrícula"], False),
        "ano": (["ano de referência", "edição do PEDE"], False),
        "inde": (["índice de desenvolvimento educacional", "nota geral", "índice geral"], False),
        "ida": (["desempenho acadêmico", "desempenho", "rendimento", "notas"], False),
        "ieg": (["engajamento", "participação", "entrega de tarefas"], False),
        "iaa": (["autoavaliação", "percepção do aluno"], False),
        "ips": (["psicossocial", "aspectos psicossociais"], False),
        "ipp": (["psicopedagógico", "avaliação psicopedagógica"], False),
        "ipv": (["ponto de virada"], False),
        "ian": (["adequação de nível", "adequação ao nível"], False),
        "pedra": (["classificação", "pedra-conceito", "faixa do INDE"], True),
        "fase_harmonizada_nome": (["fase", "fase comparável", "nível"], True),
        "etapa_ensino": (["etapa", "ciclo"], True),
        "genero": (["gênero", "sexo"], True),
        "tipo_instituicao": (["tipo de escola", "rede de ensino", "escola pública ou privada"], True),
        "nivel_defasagem": (["defasagem oficial"], True),
        "nivel_defasagem_harmonizado": (["defasagem", "defasagem comparável", "atraso escolar"], True),
        "defasagem_harmonizada": (["fases de atraso", "anos de atraso"], False),
        "faixa_ieg": (["faixa de engajamento"], True),
        "faixa_ida": (["faixa de desempenho"], True),
        "perfil_autoavaliacao": (["coerência da autoavaliação"], True),
        "movimento_pedra": (["mudança de pedra", "subiu ou caiu de pedra"], True),
        "prioridade_acompanhamento": (["risco", "nível de risco", "prioridade", "alunos em risco"], True),
        "pontos_de_atencao": (["pontuação de risco", "pontos de risco"], False),
        "sinais_de_atencao": (["motivos do risco", "sinais de risco"], False),
        "presente_no_ano_seguinte": (["permanência", "continuou no programa", "retenção"], False),
        "ingressante_no_ano": (["novato", "calouro", "entrou no ano"], False),
        "situacao_avaliacao": (["situação da avaliação"], True),
        "nota_matematica": (["matemática"], False),
        "nota_portugues": (["português"], False),
        "nota_ingles": (["inglês"], False),
    },
    "fato_transicao_anual": {
        "transicao": (["par de anos", "de um ano para o outro"], True),
        "movimento_pedra": (["mudança de pedra"], True),
        "pedra_origem": (["pedra no primeiro ano"], True),
        "pedra_destino": (["pedra no segundo ano"], True),
        "variacao_inde": (["evolução do INDE", "diferença do INDE"], False),
        "variacao_ida": (["evolução do desempenho"], False),
    },
    "dim_aluno": {
        "trajetoria_pedra": (["trajetória", "histórico de pedras"], False),
        "ultima_pedra": (["pedra mais recente"], True),
    },
    "qualidade_dados": {
        "resultado": (["situação da verificação"], True),
        "grupo": (["tipo de verificação"], True),
    },
}
COLUNAS_ESCONDIDAS = {"fato_aluno_ano": ["ra_origem", "linha_origem"]}

JUNCOES = [
    ("fato_aluno_ano", "dim_aluno", "`fato_aluno_ano`.`id_aluno` = `dim_aluno`.`id_aluno`", "MANY_TO_ONE",
     "Atributos fixos do aluno (ano de ingresso, trajetória de Pedras)."),
    ("fato_transicao_anual", "dim_aluno", "`fato_transicao_anual`.`id_aluno` = `dim_aluno`.`id_aluno`", "MANY_TO_ONE",
     "Atributos fixos do aluno para análises dos mesmos alunos em dois anos."),
    ("fato_aluno_ano", "dim_fase", "`fato_aluno_ano`.`estrutura_fases` = `dim_fase`.`estrutura_fases` AND `fato_aluno_ano`.`fase` = `dim_fase`.`fase_num`", "MANY_TO_ONE",
     "Descrição da fase original do ano (ano escolar, idade ideal, fórmula do INDE)."),
]

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. Contexto de negócio e regras (instruções gerais)

# COMMAND ----------

INSTRUCOES = f"""
# Papel
Você é o analista de dados da Associação Passos Mágicos, ONG que apoia a educação de crianças e jovens em situação de vulnerabilidade em Embu-Guaçu (SP). Responda sempre em português do Brasil. Arredonde percentuais para 1 casa e notas para 2 casas. Termine com uma frase curta dizendo o que o número significa para a gestão do programa.

# O que há nos dados
- Base PEDE (Pesquisa Extensiva do Desenvolvimento Educacional), anos de 2022 a 2025.
- Grão: cada linha de `fato_aluno_ano` é um aluno em um ano. `id_aluno` identifica o mesmo aluno em todos os anos. Para contar alunos use COUNT(DISTINCT id_aluno).
- "Avaliado" significa ter INDE no ano (`avaliado = true`). Os indicadores são nulos para quem não foi avaliado, então as médias já consideram só avaliados. Todo percentual (em fase, Pedra, prioridade, permanência) deve usar só avaliados: em 2023 e 2024 a base inclui universitários e formados sem INDE, que não existem em 2022 e 2025.
- Indicadores, todos de 0 a 10: INDE (índice geral), IAN (adequação de nível), IDA (desempenho acadêmico), IEG (engajamento), IAA (autoavaliação), IPS (psicossocial), IPP (psicopedagógico) e IPV (ponto de virada). A tabela `dim_indicador` explica cada um.
- Pedra é a faixa do INDE: Quartzo (menor), Ágata, Ametista e Topázio (maior). Ordene por `pedra_ordem`.

# Níveis de agregação
- Agregue a partir das linhas de `fato_aluno_ano` por ano, fase (`fase_harmonizada_nome`), etapa de ensino, gênero, tipo de escola, Pedra, faixa de engajamento ou prioridade.
- Indicadores são médias: use AVG, nunca SUM. Não faça média de médias.
- Para o percentual de UMA categoria (por exemplo, % na Pedra Topázio), use a média de uma condição sobre todos os avaliados: 100 * AVG(CASE WHEN pedra = 'Topázio' THEN 1.0 ELSE 0.0 END) com WHERE avaliado. Nunca coloque a própria categoria no WHERE, porque o resultado vira sempre 100%.

# Regras de cálculo
- Fase: para comparar anos use `fase_harmonizada` (número) e `fase_harmonizada_nome` (texto). A coluna `fase` é a fase original e mudou de significado em 2025.
- Defasagem: para comparar anos use `nivel_defasagem_harmonizado` ('Em fase', 'Moderada', 'Severa') e `defasagem_harmonizada` (número de fases; negativo = atrasado). As colunas `nivel_defasagem`, `defasagem` e `ian` seguem a régua oficial de cada ano, que mudou em 2025: não compare 2025 com os anos anteriores usando essas colunas.
- "Em fase" é o nível 'Em fase'. "Defasado" é 'Moderada' ou 'Severa'.
- Evolução dos mesmos alunos: use `fato_transicao_anual` (uma linha por aluno e par de anos seguidos) ou as colunas `variacao_*` de `fato_aluno_ano`. Comparar a média geral de dois anos NÃO mostra a evolução dos alunos, porque o grupo muda.
- Permanência: `presente_no_ano_seguinte` diz se o aluno aparece na base do ano seguinte. Só existe até 2024. Calcule para alunos avaliados e `fase_harmonizada <= 6`, porque quem conclui a Fase 7 sai por formatura.
- Risco: "alunos em risco" são os de `prioridade_acompanhamento = '1. Alta'`. Os níveis são '1. Alta', '2. Média' e '3. Baixa'. `pontos_de_atencao` vai de 0 a 7 e `sinais_de_atencao` lista os motivos, separados por ' · '.
- Novato é `ingressante_no_ano = true`; veterano é false.
- O ano mais recente é 2025. Se a pergunta não disser o ano, use 2025 e diga isso na resposta.

# Limites de interpretação (avise quando forem relevantes)
- IPP não existe em 2022. Ponto de virada atingido, indicação de bolsa e recomendação de psicologia só existem em 2022.
- IAA igual a zero significava "não respondeu" e foi tratado como nulo (`autoavaliacao_respondida = false`).
- O IPS de 2023 tem média muito menor que a dos outros anos, por mudança no instrumento. Não interprete como piora real.
- Não aparecer na base do ano seguinte não é o mesmo que evasão: a planilha não registra o motivo da saída.
- Correlação não é causa, e não há grupo de comparação fora do programa.
- Os dados são pseudonimizados. Não há nomes de alunos e você não deve tentar identificar pessoas.
- A tabela `qualidade_dados` lista as limitações conhecidas da base.
"""

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. Métricas, filtros e dimensões em SQL
# MAGIC
# MAGIC São as mesmas fórmulas da metric view `metricas_pede`, escritas sobre `fato_aluno_ano`, para o agente usar a definição oficial em vez de inventar uma.

# COMMAND ----------

F = "fato_aluno_ano"
MEDIDAS = [
    ("alunos", "Quantidade de alunos", f"COUNT(DISTINCT {F}.id_aluno)", ["número de alunos", "total de alunos", "quantos alunos"], None),
    ("inde_medio", "INDE médio", f"AVG({F}.inde)", ["média do INDE"], None),
    ("pct_em_fase", "% de alunos em fase (régua comparável)", f"100 * AVG(CASE WHEN {F}.avaliado THEN CASE WHEN {F}.nivel_defasagem_harmonizado = 'Em fase' THEN 1.0 ELSE 0.0 END END)",
     ["percentual em fase", "adequação de nível"], "Calculada só entre os alunos avaliados. Use esta medida para comparar anos: a régua oficial mudou em 2025."),
    ("pct_topazio", "% de alunos na Pedra Topázio", f"100 * AVG(CASE WHEN {F}.avaliado THEN CASE WHEN {F}.pedra = 'Topázio' THEN 1.0 ELSE 0.0 END END)",
     ["percentual Topázio"], "Calculada só entre os alunos avaliados."),
    ("pct_quartzo", "% de alunos na Pedra Quartzo", f"100 * AVG(CASE WHEN {F}.avaliado THEN CASE WHEN {F}.pedra = 'Quartzo' THEN 1.0 ELSE 0.0 END END)",
     ["percentual Quartzo"], "Calculada só entre os alunos avaliados."),
    ("taxa_permanencia", "Taxa de permanência no ano seguinte (%)",
     f"100 * AVG(CASE WHEN {F}.avaliado AND {F}.fase_harmonizada <= 6 AND {F}.presente_no_ano_seguinte IS NOT NULL THEN CASE WHEN {F}.presente_no_ano_seguinte THEN 1.0 ELSE 0.0 END END)",
     ["permanência", "retenção", "taxa de retenção"], "Alunos avaliados das fases Alfa a 6 que aparecem na base do ano seguinte. Não existe para 2025."),
    ("pct_prioridade_alta", "% de alunos em prioridade Alta", f"100 * AVG(CASE WHEN {F}.avaliado THEN CASE WHEN {F}.prioridade_acompanhamento = '1. Alta' THEN 1.0 ELSE 0.0 END END)",
     ["percentual em risco", "taxa de risco"], "Calculada só entre os alunos avaliados."),
]
FILTROS = [
    ("avaliados", "Alunos avaliados", f"{F}.avaliado = TRUE", ["com INDE"], None),
    ("prioridade_alta", "Alunos em prioridade Alta", f"{F}.prioridade_acompanhamento = '1. Alta'", ["alunos em risco", "alto risco"], None),
    ("fases_alfa_a_6", "Fases Alfa a 6", f"{F}.fase_harmonizada <= 6", ["base da permanência"], "Use nas análises de permanência."),
    ("ano_mais_recente", "Ano mais recente", f"{F}.ano = 2025", ["ano atual", "último ano"], None),
    ("defasados", "Alunos defasados (régua comparável)", f"{F}.nivel_defasagem_harmonizado IN ('Moderada', 'Severa')", ["atrasados", "com defasagem"], None),
]
DIMENSOES = [
    ("tempo_de_casa", "Novato ou veterano", f"CASE WHEN {F}.ingressante_no_ano THEN 'Novato' ELSE 'Veterano' END", ["novato", "veterano"], None),
    ("situacao_de_fase", "Em fase ou defasado (régua comparável)", f"CASE WHEN {F}.nivel_defasagem_harmonizado = 'Em fase' THEN 'Em fase' ELSE 'Defasado' END", ["em fase ou defasado"], None),
]

# COMMAND ----------

# MAGIC %md
# MAGIC ## 4. Perguntas de negócio sugeridas
# MAGIC
# MAGIC Aparecem na tela inicial do agente. Cobrem as perguntas do enunciado e servem de ponto de partida para quem não sabe o que perguntar.

# COMMAND ----------

PERGUNTAS_SUGERIDAS = [
    "Como evoluiu o percentual de alunos em fase de 2022 a 2025 na régua comparável?",
    "Em quais fases estão os alunos com defasagem em 2025?",
    "O desempenho (IDA) dos mesmos alunos melhorou ou piorou de 2024 para 2025?",
    "Qual a relação entre engajamento (IEG) e permanência no programa?",
    "A autoavaliação dos alunos é coerente com o desempenho?",
    "Quantos alunos estão em prioridade Alta em 2025 e em quais fases?",
    "Quais sinais de atenção são mais comuns entre os alunos de prioridade Alta?",
    "Como mudou a distribuição das Pedras de 2022 a 2025?",
    "Novatos e veteranos têm resultados diferentes?",
    "Quais limitações dos dados devo considerar antes de tirar conclusões?",
]

# COMMAND ----------

# MAGIC %md
# MAGIC ## 5. Consultas de exemplo
# MAGIC
# MAGIC Ensinam ao agente os padrões que mais geram erro: percentual sobre avaliados, permanência só nas fases Alfa a 6, evolução dos mesmos alunos e leitura dos sinais de atenção.

# COMMAND ----------

EXEMPLOS = [
    ("Como evoluiu o INDE médio e a quantidade de alunos avaliados por ano?",
     f"""SELECT ano,
       COUNT(DISTINCT id_aluno) AS alunos_avaliados,
       ROUND(AVG(inde), 2)      AS inde_medio
FROM {GOLD}.fato_aluno_ano
WHERE avaliado
GROUP BY ano
ORDER BY ano""",
     "Padrão para média de indicador por ano."),
    ("Qual a taxa de permanência no ano seguinte por faixa de engajamento?",
     f"""SELECT faixa_ieg,
       COUNT(DISTINCT id_aluno) AS alunos,
       ROUND(100 * AVG(CASE WHEN presente_no_ano_seguinte THEN 1.0 ELSE 0.0 END), 1) AS taxa_permanencia
FROM {GOLD}.fato_aluno_ano
WHERE avaliado
  AND fase_harmonizada <= 6
  AND presente_no_ano_seguinte IS NOT NULL
GROUP BY faixa_ieg
ORDER BY faixa_ieg""",
     "Padrão para qualquer pergunta de permanência, retenção ou saída: só avaliados, fases Alfa a 6, anos com ano seguinte conhecido."),
    ("Como variou o INDE dos mesmos alunos de um ano para o outro?",
     f"""SELECT transicao,
       COUNT(*)                     AS alunos_nos_dois_anos,
       ROUND(AVG(inde_origem), 2)   AS inde_medio_no_primeiro_ano,
       ROUND(AVG(inde_destino), 2)  AS inde_medio_no_segundo_ano,
       ROUND(AVG(variacao_inde), 2) AS variacao_media
FROM {GOLD}.fato_transicao_anual
GROUP BY transicao
ORDER BY transicao""",
     "Padrão para evolução dos MESMOS alunos. Troque inde por ida, ieg, iaa, ips, ipp ou ipv."),
    ("Qual a distribuição percentual das Pedras em cada ano?",
     f"""SELECT ano,
       pedra,
       COUNT(*) AS alunos,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY ano), 1) AS pct_dos_avaliados
FROM {GOLD}.fato_aluno_ano
WHERE avaliado
GROUP BY ano, pedra, pedra_ordem
ORDER BY ano, pedra_ordem""",
     "Use só quando a pergunta pede TODAS as categorias lado a lado. Para o percentual de uma única categoria, use AVG(CASE WHEN ...) sem filtrar a categoria."),
    ("Quais sinais de atenção são mais frequentes entre os alunos de prioridade Alta em 2025?",
     f"""SELECT sinal,
       COUNT(DISTINCT id_aluno) AS alunos
FROM {GOLD}.fato_aluno_ano
LATERAL VIEW explode(split(sinais_de_atencao, ' · ')) s AS sinal
WHERE ano = 2025
  AND prioridade_acompanhamento = '1. Alta'
GROUP BY sinal
ORDER BY alunos DESC""",
     "A coluna sinais_de_atencao guarda vários sinais separados por ' · '. Use split e explode para contar cada um."),
    ("Liste os alunos de prioridade Alta de uma fase em 2025, do maior para o menor número de pontos.",
     f"""SELECT id_aluno, fase_harmonizada_nome AS fase, turma, pontos_de_atencao, sinais_de_atencao,
       ROUND(ieg, 1) AS ieg, ROUND(ida, 1) AS ida, ROUND(ipv, 1) AS ipv, ROUND(inde, 2) AS inde
FROM {GOLD}.fato_aluno_ano
WHERE ano = 2025
  AND prioridade_acompanhamento = '1. Alta'
  AND fase_harmonizada_nome = :fase
ORDER BY pontos_de_atencao DESC, inde ASC""",
     "Padrão para listas de acompanhamento. O parâmetro fase recebe valores como 'Alfa', 'Fase 1', 'Fase 2'."),
    ("Novatos e veteranos têm INDE e permanência diferentes?",
     f"""SELECT ano,
       CASE WHEN ingressante_no_ano THEN 'Novato' ELSE 'Veterano' END AS tempo_de_casa,
       COUNT(DISTINCT id_aluno) AS alunos,
       ROUND(AVG(inde), 2)      AS inde_medio,
       ROUND(100 * AVG(CASE WHEN fase_harmonizada <= 6 AND presente_no_ano_seguinte IS NOT NULL
                            THEN CASE WHEN presente_no_ano_seguinte THEN 1.0 ELSE 0.0 END END), 1) AS taxa_permanencia
FROM {GOLD}.fato_aluno_ano
WHERE avaliado
GROUP BY ano, CASE WHEN ingressante_no_ano THEN 'Novato' ELSE 'Veterano' END
ORDER BY ano, tempo_de_casa""",
     "Padrão para comparar grupos de alunos em mais de uma métrica."),
    ("Quais limitações dos dados devo considerar?",
     f"""SELECT id_verificacao, grupo, verificacao, valor_observado, detalhe
FROM {GOLD}.qualidade_dados
WHERE resultado = 'Alerta'
ORDER BY id_verificacao""",
     "Use para perguntas sobre qualidade, confiabilidade ou limitações da base."),
]
PARAMETROS_DE_EXEMPLO = {"fase": ("STRING", "Fase na escala comparável, por exemplo 'Alfa', 'Fase 1' ou 'Fase 5'.", "Fase 2")}

# COMMAND ----------

# MAGIC %md
# MAGIC ## 6. Perguntas de validação, com SQL de referência
# MAGIC
# MAGIC Cada pergunta testa uma regra em que o agente poderia errar. Elas são gravadas como *benchmarks* do agente e executadas pela API no notebook 10, que compara a resposta do Genie com o resultado do SQL de referência.

# COMMAND ----------

VALIDACAO = [
    ("V01", "Qual foi o percentual de alunos em fase em cada ano, na régua comparável entre anos?",
     "Usar a defasagem harmonizada, e não a régua oficial, que mudou em 2025, e calcular só sobre avaliados.",
     f"""SELECT ano,
       ROUND(100 * AVG(CASE WHEN nivel_defasagem_harmonizado = 'Em fase' THEN 1.0 ELSE 0.0 END), 1) AS pct_em_fase
FROM {GOLD}.fato_aluno_ano
WHERE avaliado
GROUP BY ano
ORDER BY ano"""),
    ("V02", "Em 2025, quantos alunos há em cada nível de defasagem pela régua oficial do ano?",
     "Distinguir a régua oficial (nivel_defasagem) da comparável quando a pergunta pede a oficial.",
     f"""SELECT nivel_defasagem,
       COUNT(DISTINCT id_aluno) AS alunos
FROM {GOLD}.fato_aluno_ano
WHERE ano = 2025
GROUP BY nivel_defasagem
ORDER BY nivel_defasagem"""),
    ("V03", "Considerando só os alunos avaliados em 2024 e também em 2025, qual foi a variação média do IDA?",
     "Evolução dos mesmos alunos: usar a tabela de transições, e não a diferença entre as médias gerais.",
     f"""SELECT ROUND(AVG(variacao_ida), 2) AS variacao_media_ida
FROM {GOLD}.fato_transicao_anual
WHERE ano_origem = 2024 AND ano_destino = 2025"""),
    ("V04", "Qual é o IDA médio em cada faixa de engajamento?",
     "Agrupar pela faixa pronta (faixa_ieg) e usar média.",
     f"""SELECT faixa_ieg,
       ROUND(AVG(ida), 2) AS ida_medio
FROM {GOLD}.fato_aluno_ano
WHERE avaliado
GROUP BY faixa_ieg
ORDER BY faixa_ieg"""),
    ("V05", "Qual a correlação entre engajamento (IEG) e desempenho (IDA) em cada ano?",
     "Usar a função de correlação por ano.",
     f"""SELECT ano,
       ROUND(CORR(ieg, ida), 2) AS correlacao_ieg_ida
FROM {GOLD}.fato_aluno_ano
WHERE avaliado
GROUP BY ano
ORDER BY ano"""),
    ("V06", "Em cada ano, que percentual dos alunos avaliados tem autoavaliação muito acima do desempenho?",
     "Reconhecer o valor da categoria em perfil_autoavaliacao e calcular o percentual só sobre avaliados.",
     f"""SELECT ano,
       ROUND(100 * AVG(CASE WHEN perfil_autoavaliacao = 'Percepção muito acima do desempenho' THEN 1.0 ELSE 0.0 END), 1) AS pct_muito_acima
FROM {GOLD}.fato_aluno_ano
WHERE avaliado
GROUP BY ano
ORDER BY ano"""),
    ("V07", "Qual foi o IPS médio em cada ano?",
     "Média simples; a resposta deve alertar para a quebra de 2023.",
     f"""SELECT ano,
       ROUND(AVG(ips), 2) AS ips_medio
FROM {GOLD}.fato_aluno_ano
WHERE avaliado
GROUP BY ano
ORDER BY ano"""),
    ("V08", "Em 2025, qual o IPP médio dos alunos em fase e dos alunos defasados, na régua comparável?",
     "Agrupar Moderada e Severa como defasados, usando a régua comparável.",
     f"""SELECT CASE WHEN nivel_defasagem_harmonizado = 'Em fase' THEN 'Em fase' ELSE 'Defasado' END AS situacao,
       ROUND(AVG(ipp), 2) AS ipp_medio
FROM {GOLD}.fato_aluno_ano
WHERE ano = 2025 AND avaliado
GROUP BY CASE WHEN nivel_defasagem_harmonizado = 'Em fase' THEN 'Em fase' ELSE 'Defasado' END
ORDER BY situacao"""),
    ("V09", "Qual o percentual de alunos na Pedra Topázio em cada ano?",
     "Percentual sobre os alunos avaliados, e não sobre todos os alunos da base.",
     f"""SELECT ano,
       ROUND(100 * AVG(CASE WHEN pedra = 'Topázio' THEN 1.0 ELSE 0.0 END), 1) AS pct_topazio
FROM {GOLD}.fato_aluno_ano
WHERE avaliado
GROUP BY ano
ORDER BY ano"""),
    ("V10", "Quantos alunos estão em cada prioridade de acompanhamento em 2025?",
     "Contagem por categoria no ano mais recente.",
     f"""SELECT prioridade_acompanhamento,
       COUNT(DISTINCT id_aluno) AS alunos
FROM {GOLD}.fato_aluno_ano
WHERE ano = 2025 AND avaliado
GROUP BY prioridade_acompanhamento
ORDER BY prioridade_acompanhamento"""),
    ("V11", "Qual a taxa de permanência no ano seguinte para cada prioridade de acompanhamento?",
     "Permanência: só avaliados, fases Alfa a 6 e anos com ano seguinte conhecido.",
     f"""SELECT prioridade_acompanhamento,
       ROUND(100 * AVG(CASE WHEN presente_no_ano_seguinte THEN 1.0 ELSE 0.0 END), 1) AS taxa_permanencia
FROM {GOLD}.fato_aluno_ano
WHERE avaliado
  AND fase_harmonizada <= 6
  AND presente_no_ano_seguinte IS NOT NULL
GROUP BY prioridade_acompanhamento
ORDER BY prioridade_acompanhamento"""),
    ("V12", "De 2024 para 2025, quantos alunos subiram, mantiveram ou caíram de Pedra?",
     "Movimento de Pedra dos mesmos alunos em uma transição específica.",
     f"""SELECT movimento_pedra,
       COUNT(*) AS alunos
FROM {GOLD}.fato_transicao_anual
WHERE ano_origem = 2024 AND ano_destino = 2025
GROUP BY movimento_pedra
ORDER BY movimento_pedra"""),
    ("V13", "Qual a taxa de permanência no ano seguinte por Pedra?",
     "Permanência por categoria ordenada, com as mesmas restrições da V11.",
     f"""SELECT pedra,
       ROUND(100 * AVG(CASE WHEN presente_no_ano_seguinte THEN 1.0 ELSE 0.0 END), 1) AS taxa_permanencia
FROM {GOLD}.fato_aluno_ano
WHERE avaliado
  AND fase_harmonizada <= 6
  AND presente_no_ano_seguinte IS NOT NULL
GROUP BY pedra, pedra_ordem
ORDER BY pedra_ordem"""),
    ("V14", "Em 2025, qual o INDE médio por tipo de escola?",
     "Reconhecer 'tipo de escola' como tipo_instituicao.",
     f"""SELECT tipo_instituicao,
       ROUND(AVG(inde), 2) AS inde_medio
FROM {GOLD}.fato_aluno_ano
WHERE ano = 2025 AND avaliado
GROUP BY tipo_instituicao
ORDER BY inde_medio DESC"""),
    ("V15", "Quantos alunos novatos de 2024 não voltaram em 2025?",
     "Combinar novato, permanência e as restrições de fase.",
     f"""SELECT COUNT(DISTINCT id_aluno) AS novatos_que_nao_voltaram
FROM {GOLD}.fato_aluno_ano
WHERE ano = 2024
  AND avaliado
  AND ingressante_no_ano
  AND fase_harmonizada <= 6
  AND presente_no_ano_seguinte = false"""),
]

# COMMAND ----------

# MAGIC %md
# MAGIC ## 7. Montagem da configuração

# COMMAND ----------

def montar_espaco(com_snippets=True, com_metric_view=True):
    tabelas = []
    for nome in sorted(TABELAS):
        configuracoes = {}
        for coluna, (sinonimos, categoria) in COLUNAS.get(nome, {}).items():
            configuracoes[coluna] = {"column_name": coluna, "synonyms": sinonimos}
            if categoria:
                configuracoes[coluna].update({"enable_entity_matching": True, "enable_format_assistance": True})
        for coluna in COLUNAS_ESCONDIDAS.get(nome, []):
            configuracoes[coluna] = {"column_name": coluna, "exclude": True}
        tabela = {"identifier": f"{GOLD}.{nome}", "description": [TABELAS[nome]]}
        if configuracoes:
            tabela["column_configs"] = [configuracoes[c] for c in sorted(configuracoes)]
        tabelas.append(tabela)

    fontes = {"tables": tabelas}
    if com_metric_view:
        fontes["metric_views"] = [{"identifier": f"{GOLD}.{nome}", "description": [desc]} for nome, desc in sorted(VISOES_DE_METRICAS.items())]

    exemplos = []
    for pergunta, sql, orientacao in EXEMPLOS:
        exemplo = {"id": novo_id("exemplo", pergunta), "question": [pergunta], "sql": linhas(sql), "usage_guidance": [orientacao]}
        usados = [p for p in PARAMETROS_DE_EXEMPLO if f":{p}" in sql]
        if usados:
            exemplo["parameters"] = [{"name": p, "type_hint": PARAMETROS_DE_EXEMPLO[p][0], "description": [PARAMETROS_DE_EXEMPLO[p][1]],
                                      "default_value": {"values": [PARAMETROS_DE_EXEMPLO[p][2]]}} for p in usados]
        exemplos.append(exemplo)

    instrucoes = {
        "text_instructions": [{"id": novo_id("instrucoes"), "content": linhas(INSTRUCOES)}],
        "example_question_sqls": sorted(exemplos, key=lambda e: e["id"]),
        "join_specs": sorted(({"id": novo_id("juncao", esq, dir_), "left": {"identifier": f"{GOLD}.{esq}", "alias": esq},
                               "right": {"identifier": f"{GOLD}.{dir_}", "alias": dir_},
                               "sql": [condicao, f"--rt=FROM_RELATIONSHIP_TYPE_{tipo}--"], "comment": [comentario]}
                              for esq, dir_, condicao, tipo, comentario in JUNCOES), key=lambda j: j["id"]),
    }
    if com_snippets:
        def trecho(tipo, apelido, nome, sql, sinonimos, instrucao, com_apelido=True):
            item = {"id": novo_id(tipo, apelido), "sql": [sql], "display_name": nome, "synonyms": sinonimos}
            if com_apelido:
                item["alias"] = apelido
            if instrucao:
                item["instruction"] = [instrucao]
            return item
        instrucoes["sql_snippets"] = {
            "measures": sorted((trecho("medida", *m) for m in MEDIDAS), key=lambda t: t["id"]),
            "filters": sorted((trecho("filtro", *f, com_apelido=False) for f in FILTROS), key=lambda t: t["id"]),
            "expressions": sorted((trecho("dimensao", *d) for d in DIMENSOES), key=lambda t: t["id"]),
        }

    return {
        "version": 2,
        "config": {"sample_questions": sorted(({"id": novo_id("sugerida", p), "question": [p]} for p in PERGUNTAS_SUGERIDAS), key=lambda s: s["id"])},
        "data_sources": fontes,
        "instructions": instrucoes,
        "benchmarks": {"questions": sorted(({"id": novo_id("validacao", codigo), "question": [pergunta], "answer": [{"format": "SQL", "content": linhas(sql)}]}
                                            for codigo, pergunta, _, sql in VALIDACAO), key=lambda b: b["id"])},
    }


ESPACO = montar_espaco()
print(f"{len(TABELAS)} tabelas + {len(VISOES_DE_METRICAS)} metric view · {len(JUNCOES)} junções · {len(MEDIDAS)} medidas, {len(FILTROS)} filtros, {len(DIMENSOES)} dimensões · "
      f"{len(EXEMPLOS)} consultas de exemplo · {len(PERGUNTAS_SUGERIDAS)} perguntas sugeridas · {len(VALIDACAO)} perguntas de validação")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 8. Conferência
# MAGIC
# MAGIC Todas as consultas de exemplo e de referência, e todas as medidas, filtros e dimensões, são executadas antes de o agente ser criado. Uma consulta de exemplo errada ensinaria o erro ao agente.

# COMMAND ----------

def local(sql):
    """No Spark local não existe o catálogo do Unity Catalog: as consultas rodam sem o prefixo."""
    return sql if EM_DATABRICKS else sql.replace(f"{CATALOGO}.", "")


resultados_de_referencia = {}
for pergunta, sql, _ in EXEMPLOS:
    consulta = sql
    for parametro, (_, _, padrao) in PARAMETROS_DE_EXEMPLO.items():
        consulta = consulta.replace(f":{parametro}", f"'{padrao}'")
    assert spark.sql(local(consulta)).count() > 0, f"Consulta de exemplo sem resultado: {pergunta}"
for codigo, pergunta, _, sql in VALIDACAO:
    resultados_de_referencia[codigo] = [list(linha) for linha in spark.sql(local(sql)).collect()]
    assert resultados_de_referencia[codigo], f"SQL de referência sem resultado: {codigo}"
for apelido, _, sql, _, _ in MEDIDAS:
    spark.sql(local(f"SELECT {sql} AS {apelido} FROM {GOLD}.{F}")).collect()
for apelido, _, sql, _, _ in DIMENSOES:
    assert spark.sql(local(f"SELECT {sql} AS {apelido}, COUNT(*) FROM {GOLD}.{F} GROUP BY {sql}")).count() > 1, f"Dimensão com um só valor: {apelido}"
for apelido, _, sql, _, _ in FILTROS:
    assert spark.sql(local(f"SELECT COUNT(*) FROM {GOLD}.{F} WHERE {sql}")).first()[0] > 0, f"Filtro sem linhas: {apelido}"
colunas_reais = {nome: set(spark.table(local(f"{GOLD}.{nome}")).columns) for nome in TABELAS}
for nome in TABELAS:
    for coluna in list(COLUNAS.get(nome, {})) + COLUNAS_ESCONDIDAS.get(nome, []):
        assert coluna in colunas_reais[nome], f"Coluna inexistente na configuração: {nome}.{coluna}"
print("Conferido: consultas de exemplo, SQL de referência, medidas, filtros, dimensões e colunas configuradas.")
print("\nResultado esperado das perguntas de validação (SQL de referência):")
for codigo, pergunta, _, _ in VALIDACAO:
    print(f"  {codigo} {pergunta}\n      {resultados_de_referencia[codigo]}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 9. Criação ou atualização do agente

# COMMAND ----------

if EM_DATABRICKS:
    from databricks.sdk import WorkspaceClient

    w = WorkspaceClient()
    usuario = w.current_user.me().user_name
    pasta = f"/Users/{usuario}/datathon-passos-magicos"
    w.workspace.mkdirs(pasta)                      # pasta do workspace onde o produto fica (criada se não existir)
    armazem = next(iter(w.warehouses.list())).id

    espacos = w.api_client.do("GET", "/api/2.0/genie/spaces", query={"page_size": 100}).get("spaces", [])
    atual = next((e for e in espacos if e.get("title") == NOME_AGENTE), None)

    # Tenta a configuração completa; se o workspace recusar algum recurso opcional, grava a versão sem ele e avisa.
    tentativas = [("completa", montar_espaco(True, True)), ("sem metric view", montar_espaco(True, False)),
                  ("sem medidas/filtros em SQL", montar_espaco(False, True)), ("mínima", montar_espaco(False, False))]
    resposta, variante, recusas = None, None, []
    for nome_variante, espaco in tentativas:
        corpo = {"title": NOME_AGENTE, "description": DESCRICAO_AGENTE, "warehouse_id": armazem, "serialized_space": json.dumps(espaco, ensure_ascii=False)}
        try:
            if atual:
                resposta = w.api_client.do("PATCH", f"/api/2.0/genie/spaces/{atual['space_id']}", body=corpo)
            else:
                resposta = w.api_client.do("POST", "/api/2.0/genie/spaces", body={**corpo, "parent_path": pasta})
            variante = nome_variante
            break
        except Exception as erro:  # noqa: BLE001
            recusas.append(f"{nome_variante}: {str(erro)[:600]}")
    for recusa in recusas:
        print("RECUSADA ->", recusa)
    assert resposta, "Não foi possível criar o agente Genie."

    id_agente = resposta["space_id"]
    url_agente = f"{w.config.host}/genie/rooms/{id_agente}"
    print(("Atualizado" if atual else "Criado") + f": {NOME_AGENTE} (configuração {variante})")
    print("Endereço:", url_agente)

    spark.sql("""CREATE TABLE IF NOT EXISTS passos_gold.registro_entregas (
                   entrega STRING COMMENT 'Tipo de produto publicado: dashboard ou agente_genie.',
                   nome STRING COMMENT 'Nome do produto no workspace.',
                   identificador STRING COMMENT 'Identificador do produto no Databricks.',
                   url STRING COMMENT 'Endereço para abrir o produto.',
                   observacao STRING COMMENT 'Detalhes da última publicação.',
                   atualizado_em TIMESTAMP COMMENT 'Momento da última publicação (UTC).')
                 COMMENT 'Endereços dos produtos publicados pelo pipeline (dashboard e agente Genie). Grão: uma linha por entrega.'""")
    spark.sql("DELETE FROM passos_gold.registro_entregas WHERE entrega = 'agente_genie'")
    observacao = f"Configuração {variante}." + ("".join(f" Recusada -> {r}" for r in recusas))
    spark.createDataFrame([("agente_genie", NOME_AGENTE, id_agente, url_agente, observacao)], "entrega string, nome string, identificador string, url string, observacao string") \
         .selectExpr("*", "current_timestamp() AS atualizado_em").write.mode("append").saveAsTable("passos_gold.registro_entregas")
else:
    raiz = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    with open(os.path.join(raiz, "genie", "espaco_genie.json"), "w", encoding="utf-8") as arquivo:
        json.dump(ESPACO, arquivo, ensure_ascii=False, indent=2)
    with open(os.path.join(raiz, "genie", "resultados_de_referencia.json"), "w", encoding="utf-8") as arquivo:
        json.dump({c: {"pergunta": p, "o_que_testa": t, "sql_de_referencia": s, "resultado_esperado": resultados_de_referencia[c]} for c, p, t, s in VALIDACAO},
                  arquivo, ensure_ascii=False, indent=2, default=str)
    print("Configuração gravada em genie/espaco_genie.json e genie/resultados_de_referencia.json")
