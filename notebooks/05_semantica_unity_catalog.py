# Databricks notebook source
# MAGIC %md
# MAGIC # 05 · Semântica no Unity Catalog
# MAGIC
# MAGIC **Objetivo:** gravar no próprio catálogo o significado de cada tabela e de cada coluna da Gold, as chaves e os relacionamentos, e uma *metric view* com as métricas oficiais do projeto.
# MAGIC
# MAGIC **Por que isso importa:** o Genie lê esses metadados para decidir qual tabela e qual coluna usar. Uma descrição precisa aqui evita respostas inconsistentes lá (requisito 1 do enunciado: contexto e semântica de negócio).
# MAGIC
# MAGIC O que este notebook faz:
# MAGIC
# MAGIC 1. aplica comentário de tabela e de coluna a partir de um único dicionário (abaixo) e **falha se alguma coluna ficar sem descrição**;
# MAGIC 2. declara chaves primárias e estrangeiras (informativas), que o Genie usa para saber como juntar as tabelas;
# MAGIC 3. grava o dicionário como tabela (`passos_gold.dicionario_dados`), para que ele também possa ser consultado;
# MAGIC 4. cria a metric view `passos_gold.metricas_pede`, com as regras de cálculo de cada métrica em um só lugar.

# COMMAND ----------

dbutils.widgets.text("catalogo", "workspace", "Catálogo do Unity Catalog")
CATALOGO = dbutils.widgets.get("catalogo")
spark.sql(f"USE CATALOG {CATALOGO}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1. Dicionário de dados da camada Gold

# COMMAND ----------

DICIONARIO = {
    "passos_gold.fato_aluno_ano": {
        "comentario": (
            "Tabela principal do projeto. Grão: uma linha por aluno e por ano do PEDE (2022 a 2025). "
            "Reúne perfil, fase, indicadores (INDE, IAN, IDA, IEG, IAA, IPS, IPP, IPV), Pedra, evolução em relação ao ano anterior, "
            "permanência no ano seguinte e prioridade de acompanhamento. Use id_aluno para acompanhar o mesmo aluno entre anos. "
            "Médias de indicadores devem considerar apenas avaliado = true (os indicadores já ficam nulos para quem não foi avaliado). "
            "Para comparar fases entre anos use fase_harmonizada, porque as fases mudaram em 2025."
        ),
        "chave_primaria": ["id_aluno", "ano"],
        "colunas": {
            "id_aluno": "Identificador estável do aluno entre os anos. RA-n para quem aparece em 2022, 2023 ou 2024 e N25-n para quem só aparece em 2025. É a única chave correta para acompanhar o aluno no tempo.",
            "ano": "Ano de referência do PEDE (Pesquisa Extensiva do Desenvolvimento Educacional): 2022, 2023, 2024 ou 2025.",
            "genero": "Gênero do aluno: Feminino ou Masculino. Vale a informação da aba mais recente.",
            "ano_nascimento": "Ano de nascimento do aluno.",
            "idade": "Idade do aluno informada na planilha daquele ano, em anos completos.",
            "ano_ingresso": "Ano em que o aluno entrou na Passos Mágicos. Menor ano informado entre as abas. Para alunos que só aparecem a partir de 2024, o valor 2021 pode significar 2021 ou antes.",
            "anos_no_programa": "Tempo de casa: ano menos ano_ingresso. Zero significa que o aluno ingressou naquele ano.",
            "ingressante_no_ano": "Verdadeiro se o aluno entrou na Passos Mágicos naquele ano (novato). Falso para veteranos.",
            "tipo_instituicao": "Tipo da escola regular do aluno, padronizado: Pública, Privada com bolsa ou parceria, Privada, Outra situação (por exemplo, já concluiu o ensino médio) ou Não informado.",
            "escola": "Nome da escola regular do aluno. Só existe em 2024 e 2025.",
            "fase": "Fase da Passos Mágicos em que o aluno está naquele ano, como número (Alfa = 0). ATENÇÃO: a numeração mudou em 2025. Para comparar anos use fase_harmonizada.",
            "turma": "Turma do aluno dentro da fase (por exemplo 3B ou ALFA A).",
            "estrutura_fases": "Estrutura de fases vigente no ano: 'Estrutura até 2024 (Alfa a Fase 9)' ou 'Estrutura de 2025 (Alfa a Fase 13)'.",
            "fase_harmonizada": "Fase do aluno na escala usada até 2024 (0 = Alfa, 1 a 7 = fases escolares, 8 = universitários, 9 = formados). Em 2025 é obtida pela correspondência oficial de fases. Use esta coluna para análises por fase que comparam anos.",
            "fase_harmonizada_nome": "Nome da fase harmonizada: Alfa, Fase 1 a Fase 7, Fase 8 (universitários) ou Fase 9 (formados).",
            "etapa_ensino": "Agrupamento das fases harmonizadas: '1. Alfa a Fase 2 (até o 6º ano)', '2. Fases 3 e 4 (7º ao 9º ano)', '3. Fases 5 a 7 (ensino médio)' ou '4. Fases 8 e 9 (universitários e formados)'.",
            "casa_magica": "Verdadeiro para alunos da Casa Mágica (ensino médio técnico com bolsa): Fase 11 em 2025 e turma 7E em 2024.",
            "publico_escolar": "Verdadeiro para fases escolares (Alfa a Fase 7 na escala harmonizada). Falso para universitários e formados, que só aparecem em 2023 e 2024 e não têm INDE.",
            "fase_ideal": "Fase ideal para a idade do aluno, na numeração do próprio ano.",
            "defasagem": "Defasagem oficial: fase em que o aluno está menos a fase ideal. Negativo = aluno atrasado em relação à idade. Zero ou positivo = em fase ou adiantado.",
            "nivel_defasagem": "Classificação oficial da defasagem (base do IAN): 'Em fase' (defasagem maior ou igual a 0), 'Moderada' (-1 ou -2) ou 'Severa' (menor que -2). Em 2025 a régua mudou e mais alunos aparecem defasados; para comparar anos use nivel_defasagem_harmonizado.",
            "ian": "IAN, Indicador de Adequação de Nível: 10 se o aluno está em fase, 5 se a defasagem é moderada e 2,5 se é severa.",
            "defasagem_harmonizada": "Defasagem recalculada na escala de fases usada até 2024. Igual à oficial em 2022, 2023 e 2024. Em 2025 é uma estimativa que permite comparar com os anos anteriores.",
            "nivel_defasagem_harmonizado": "Classificação da defasagem harmonizada: 'Em fase', 'Moderada' ou 'Severa'. Use para comparar a defasagem entre anos.",
            "avaliado": "Verdadeiro se o aluno tem INDE no ano. Universitários e formados de 2023 e 2024 não foram avaliados.",
            "situacao_avaliacao": "Situação do aluno na avaliação do ano: 'Avaliado', 'Sem INDE (não avaliado)' ou 'Sem INDE (marcado INCLUIR na origem)'.",
            "inde": "INDE, Índice de Desenvolvimento Educacional, de 0 a 10. Nota global do aluno no ano, soma ponderada dos sete indicadores. Nulo se o aluno não foi avaliado.",
            "pedra": "Pedra-conceito do aluno no ano, pela faixa do INDE: Quartzo (abaixo de 6), Ágata (6 a 7), Ametista (7 a 8) ou Topázio (8 ou mais). Quartzo é a mais baixa e Topázio a mais alta.",
            "pedra_ordem": "Ordem da Pedra para ordenar e comparar: 1 = Quartzo, 2 = Ágata, 3 = Ametista, 4 = Topázio.",
            "ida": "IDA, Indicador de Desempenho Acadêmico, de 0 a 10: média das notas de Matemática, Português e Inglês nas provas da Passos Mágicos.",
            "ieg": "IEG, Indicador de Engajamento, de 0 a 10: entrega das lições de casa e participação em atividades.",
            "iaa": "IAA, Indicador de Autoavaliação, de 0 a 10: como o aluno se sente consigo, com os estudos, a família, os amigos e a Passos Mágicos. Nulo quando o aluno não respondeu o questionário (na planilha esses casos vêm como zero).",
            "autoavaliacao_respondida": "Verdadeiro se o aluno respondeu a autoavaliação (IAA maior que zero na planilha). Falso se não respondeu. Em 2023, 186 alunos avaliados não responderam.",
            "ips": "IPS, Indicador Psicossocial, de 0 a 10: avaliação das psicólogas. A média de 2023 é bem menor que a dos outros anos por mudança de critério; não compare 2023 com os demais em valor absoluto.",
            "ipp": "IPP, Indicador Psicopedagógico, de 0 a 10: avaliação de pedagogos e professores. Não existe em 2022.",
            "ipv": "IPV, Indicador do Ponto de Virada, de 0 a 10: avaliação do conselho sobre o aluno estar pronto para transformar a vida pela educação.",
            "nota_matematica": "Nota de Matemática nas provas da Passos Mágicos, de 0 a 10.",
            "nota_portugues": "Nota de Português nas provas da Passos Mágicos, de 0 a 10.",
            "nota_ingles": "Nota de Inglês, de 0 a 10. Só existe para as fases mais avançadas (a partir da Fase 3; em 2025, a partir da Fase 4).",
            "faixa_ieg": "Faixa de engajamento: '1. Abaixo de 7', '2. De 7 a 8', '3. De 8 a 9' ou '4. De 9 a 10'.",
            "faixa_ida": "Faixa de desempenho acadêmico: '1. Abaixo de 5', '2. De 5 a 7' ou '3. De 7 a 10'.",
            "diferenca_iaa_ida": "Autoavaliação menos desempenho (IAA menos IDA). Positivo = o aluno se avalia acima do que as notas mostram.",
            "perfil_autoavaliacao": "Coerência entre percepção e desempenho: 'Percepção muito acima do desempenho' (IAA pelo menos 3 pontos acima do IDA), 'Percepção próxima do desempenho', 'Percepção abaixo do desempenho' (IAA pelo menos 1 ponto abaixo do IDA) ou 'Autoavaliação não respondida'.",
            "presente_no_ano_anterior": "Verdadeiro se o mesmo aluno aparece na base do ano anterior.",
            "inde_ano_anterior": "INDE do mesmo aluno no ano anterior.",
            "variacao_inde": "Variação do INDE do aluno em relação ao ano anterior (INDE do ano menos INDE do ano anterior).",
            "pedra_ano_anterior": "Pedra do mesmo aluno no ano anterior.",
            "movimento_pedra": "Movimento de Pedra em relação ao ano anterior: 'Subiu', 'Manteve' ou 'Caiu'. Nulo se o aluno não foi avaliado nos dois anos.",
            "variacao_ida": "Variação do IDA do aluno em relação ao ano anterior.",
            "variacao_ieg": "Variação do IEG do aluno em relação ao ano anterior.",
            "variacao_iaa": "Variação do IAA do aluno em relação ao ano anterior (só quando respondeu nos dois anos).",
            "variacao_ips": "Variação do IPS do aluno em relação ao ano anterior.",
            "variacao_ipp": "Variação do IPP do aluno em relação ao ano anterior (disponível a partir de 2024).",
            "variacao_ipv": "Variação do IPV do aluno em relação ao ano anterior.",
            "variacao_defasagem_harmonizada": "Variação da defasagem harmonizada em relação ao ano anterior. Positivo = o aluno recuperou atraso.",
            "presente_no_ano_seguinte": "Permanência: verdadeiro se o aluno aparece na base do ano seguinte, falso se não aparece. Nulo em 2025 (ainda não há ano seguinte). Não aparecer é um sinal de saída do programa, mas a planilha não registra o motivo.",
            "pedra_ano_seguinte": "Pedra do mesmo aluno no ano seguinte.",
            "inde_ano_seguinte": "INDE do mesmo aluno no ano seguinte.",
            "pontos_de_atencao": "Pontuação de atenção, de 0 a 7. Soma: IEG abaixo de 7 (3 pontos), de 7 a 8 (2) ou de 8 a 9 (1); IDA abaixo de 5 (1); IPV abaixo de 6,5 (1); defasagem harmonizada de 2 fases ou mais (1); queda de INDE de 0,5 ou mais em relação ao ano anterior (1).",
            "prioridade_acompanhamento": "Prioridade de acompanhamento do aluno: '1. Alta' (4 pontos de atenção ou mais), '2. Média' (2 ou 3) ou '3. Baixa' (0 ou 1). No histórico, 52% dos alunos de prioridade Alta não voltaram no ano seguinte, contra 17% dos de prioridade Baixa.",
            "sinais_de_atencao": "Texto com os sinais que geraram pontos de atenção para o aluno naquele ano.",
            "atingiu_ponto_virada": "Verdadeiro se o aluno atingiu o Ponto de Virada. Só existe em 2022.",
            "indicado_bolsa": "Verdadeiro se o aluno foi indicado para bolsa de estudo. Só existe em 2022.",
            "recomendacao_psicologia": "Recomendação da equipe de psicologia. Só existe em 2022: Sem limitações, Requer avaliação, Não atendido, Não indicado ou Não avaliado.",
            "ra_origem": "RA do aluno como está escrito na planilha daquele ano. NÃO use para cruzar anos: o RA de 2025 foi renumerado. Serve para localizar a linha na planilha original.",
            "linha_origem": "Número da linha do aluno na aba da planilha original, para rastreabilidade.",
        },
    },
    "passos_gold.fato_transicao_anual": {
        "comentario": (
            "Trajetória do aluno entre dois anos seguidos. Grão: uma linha por aluno e por par de anos (2022 → 2023, 2023 → 2024, 2024 → 2025), "
            "apenas para alunos avaliados nos dois anos. Traz o valor de cada indicador na origem, no destino e a variação. "
            "Use para perguntas sobre quem subiu ou caiu de Pedra e sobre o que mudou junto."
        ),
        "chave_primaria": ["id_aluno", "ano_origem"],
        "colunas": {
            "id_aluno": "Identificador estável do aluno.",
            "ano_origem": "Primeiro ano do par (2022, 2023 ou 2024).",
            "ano_destino": "Segundo ano do par, sempre o ano seguinte ao de origem.",
            "transicao": "Rótulo do par de anos: '2022 → 2023', '2023 → 2024' ou '2024 → 2025'.",
            "genero": "Gênero do aluno.",
            "tipo_instituicao": "Tipo da escola regular do aluno no ano de origem.",
            "ingressante_no_ano_origem": "Verdadeiro se o aluno era novato no ano de origem.",
            "fase_harmonizada_origem": "Fase harmonizada do aluno no ano de origem (0 = Alfa).",
            "fase_harmonizada_nome_origem": "Nome da fase harmonizada no ano de origem.",
            "fase_harmonizada_destino": "Fase harmonizada do aluno no ano de destino.",
            "fases_avancadas": "Quantas fases (escala harmonizada) o aluno avançou entre os dois anos.",
            "etapa_ensino_origem": "Etapa de ensino do aluno no ano de origem.",
            "pedra_origem": "Pedra do aluno no ano de origem.",
            "pedra_destino": "Pedra do aluno no ano de destino.",
            "pedras_avancadas": "Diferença de Pedra entre os anos (por exemplo, +1 = de Ágata para Ametista; -1 = de Ametista para Ágata).",
            "movimento_pedra": "Movimento de Pedra entre os dois anos: 'Subiu', 'Manteve' ou 'Caiu'.",
            "inde_origem": "INDE no ano de origem.",
            "inde_destino": "INDE no ano de destino.",
            "variacao_inde": "INDE do destino menos INDE da origem.",
            "ida_origem": "IDA no ano de origem.",
            "ida_destino": "IDA no ano de destino.",
            "variacao_ida": "IDA do destino menos IDA da origem.",
            "ieg_origem": "IEG no ano de origem.",
            "ieg_destino": "IEG no ano de destino.",
            "variacao_ieg": "IEG do destino menos IEG da origem.",
            "iaa_origem": "IAA no ano de origem (nulo se não respondeu).",
            "iaa_destino": "IAA no ano de destino (nulo se não respondeu).",
            "variacao_iaa": "IAA do destino menos IAA da origem.",
            "ips_origem": "IPS no ano de origem.",
            "ips_destino": "IPS no ano de destino.",
            "variacao_ips": "IPS do destino menos IPS da origem. Transições que envolvem 2023 refletem a mudança de critério do IPS naquele ano.",
            "ipp_origem": "IPP no ano de origem (não existe em 2022).",
            "ipp_destino": "IPP no ano de destino.",
            "variacao_ipp": "IPP do destino menos IPP da origem.",
            "ipv_origem": "IPV no ano de origem.",
            "ipv_destino": "IPV no ano de destino.",
            "variacao_ipv": "IPV do destino menos IPV da origem.",
            "defasagem_harmonizada_origem": "Defasagem harmonizada no ano de origem.",
            "defasagem_harmonizada_destino": "Defasagem harmonizada no ano de destino.",
            "variacao_defasagem_harmonizada": "Variação da defasagem harmonizada. Positivo = recuperou atraso.",
            "prioridade_acompanhamento_origem": "Prioridade de acompanhamento que o aluno tinha no ano de origem.",
            "recomendacao_psicologia_origem": "Recomendação da psicologia no ano de origem (só existe para 2022).",
        },
    },
    "passos_gold.fato_historico_pedra": {
        "comentario": (
            "Pedra de cada aluno em cada ano, de 2020 a 2025. Grão: uma linha por aluno e ano. "
            "De 2022 em diante vale a Pedra da aba do próprio ano. 2020 e 2021 não têm aba: a Pedra vem das colunas de histórico. "
            "Use para trajetórias longas de Pedra."
        ),
        "chave_primaria": ["id_aluno", "ano"],
        "colunas": {
            "id_aluno": "Identificador estável do aluno.",
            "ano": "Ano da Pedra, de 2020 a 2025.",
            "pedra": "Pedra-conceito do aluno no ano: Quartzo, Ágata, Ametista ou Topázio.",
            "pedra_ordem": "Ordem da Pedra: 1 = Quartzo, 2 = Ágata, 3 = Ametista, 4 = Topázio.",
            "origem_da_informacao": "De onde veio a Pedra: 'Aba do próprio ano' ou 'Coluna de histórico de uma aba posterior'.",
            "ano_da_aba": "Ano da aba da planilha de onde a informação foi lida.",
        },
    },
    "passos_gold.dim_aluno": {
        "comentario": (
            "Cadastro consolidado dos alunos. Grão: uma linha por aluno. Traz gênero, nascimento, ano de ingresso, "
            "em quais anos o aluno aparece na base e um resumo da trajetória de INDE e de Pedra."
        ),
        "chave_primaria": ["id_aluno"],
        "colunas": {
            "id_aluno": "Identificador estável do aluno.",
            "genero": "Gênero do aluno: Feminino ou Masculino.",
            "ano_nascimento": "Ano de nascimento.",
            "data_nascimento": "Data de nascimento. Nula para quem só aparece em 2022, porque aquela aba só traz o ano.",
            "ano_ingresso": "Ano de entrada na Passos Mágicos.",
            "ano_ingresso_pode_ser_anterior_a_2021": "Verdadeiro quando o ano de ingresso 2021 pode significar 2021 ou antes (limitação das abas de 2024 e 2025).",
            "primeiro_ano_na_base": "Primeiro ano em que o aluno aparece no PEDE (entre 2022 e 2025).",
            "ultimo_ano_na_base": "Último ano em que o aluno aparece no PEDE.",
            "qtd_anos_na_base": "Em quantos anos do PEDE (de 1 a 4) o aluno aparece.",
            "anos_na_base": "Lista dos anos em que o aluno aparece, por exemplo '2022, 2023, 2024'.",
            "presente_em_2022": "Verdadeiro se o aluno aparece na base de 2022.",
            "presente_em_2023": "Verdadeiro se o aluno aparece na base de 2023.",
            "presente_em_2024": "Verdadeiro se o aluno aparece na base de 2024.",
            "presente_em_2025": "Verdadeiro se o aluno aparece na base de 2025.",
            "tipo_instituicao_mais_recente": "Tipo da escola regular no ano mais recente do aluno.",
            "fase_harmonizada_mais_recente": "Fase harmonizada no ano mais recente do aluno.",
            "primeiro_inde": "INDE do primeiro ano em que o aluno foi avaliado.",
            "ultimo_inde": "INDE do último ano em que o aluno foi avaliado.",
            "primeira_pedra": "Pedra do primeiro ano em que o aluno foi avaliado.",
            "ultima_pedra": "Pedra do último ano em que o aluno foi avaliado.",
            "trajetoria_pedra": "Comparação entre a primeira e a última Pedra do aluno: 'Subiu de Pedra', 'Manteve a Pedra', 'Caiu de Pedra' ou 'Menos de dois anos avaliados'.",
            "genero_divergente_entre_anos": "Verdadeiro se a planilha traz gêneros diferentes para o aluno em anos diferentes.",
        },
    },
    "passos_gold.dim_fase": {
        "comentario": (
            "Significado de cada fase da Passos Mágicos nas duas estruturas: até 2024 (Alfa a Fase 9) e a de 2025 (Alfa a Fase 13). "
            "Grão: uma linha por estrutura e fase. Mostra o ano escolar, a idade ideal e a fase equivalente na escala harmonizada."
        ),
        "chave_primaria": ["estrutura_fases", "fase_num"],
        "colunas": {
            "estrutura_fases": "Estrutura de fases: 'Estrutura até 2024 (Alfa a Fase 9)' ou 'Estrutura de 2025 (Alfa a Fase 13)'.",
            "fase_num": "Número da fase na estrutura (Alfa = 0).",
            "fase_nome": "Nome da fase na estrutura.",
            "ano_escolar": "Ano escolar correspondente à fase.",
            "idade_ideal": "Idade ideal do aluno para a fase.",
            "fase_harmonizada": "Fase equivalente na escala usada até 2024.",
            "fase_harmonizada_nome": "Nome da fase equivalente na escala usada até 2024.",
            "etapa_ensino": "Agrupamento da fase: até o 6º ano, 7º ao 9º ano, ensino médio, ou universitários e formados.",
            "formula_inde": "Fórmula do INDE aplicada à fase: Padrão, Universitários, Casa Mágica ou Sem INDE.",
        },
    },
    "passos_gold.dim_indicador": {
        "comentario": (
            "Dicionário de negócio dos indicadores do PEDE. Grão: uma linha por indicador (INDE, PEDRA, IAN, IDA, IEG, IAA, IPS, IPP, IPV). "
            "Explica o que cada um mede, como é calculado, o peso no INDE e os cuidados de interpretação."
        ),
        "chave_primaria": ["sigla"],
        "colunas": {
            "sigla": "Sigla do indicador.",
            "nome": "Nome completo do indicador.",
            "dimensao": "Dimensão a que o indicador pertence: Acadêmica, Psicossocial, Psicopedagógica ou Índice global.",
            "origem": "De onde vem a medida: registros administrativos, provas, questionário do aluno ou avaliação do conselho.",
            "o_que_mede": "O que o indicador mede, em linguagem de negócio.",
            "como_e_calculado": "Regra de cálculo do indicador.",
            "peso_no_inde_padrao": "Peso do indicador na fórmula padrão do INDE (por exemplo 0,20 = 20%).",
            "anos_disponiveis": "Anos em que o indicador existe na base.",
            "cuidados_de_interpretacao": "Limitações e cuidados ao interpretar o indicador.",
        },
    },
    "passos_gold.qualidade_dados": {
        "comentario": (
            "Resultado das verificações de qualidade dos dados. Grão: uma linha por verificação. "
            "Resultado 'OK' = regra atendida; 'Alerta' = limitação conhecida, tratada e documentada; 'Falha' = precisa de correção."
        ),
        "chave_primaria": ["id_verificacao"],
        "colunas": {
            "id_verificacao": "Código da verificação.",
            "grupo": "Grupo da verificação: Reconciliação, Chaves, Domínios, Regras de negócio, Vínculo entre anos, Completude ou Correções aplicadas.",
            "tabela": "Tabela verificada.",
            "verificacao": "O que foi verificado.",
            "resultado": "Resultado: OK, Alerta ou Falha.",
            "valor_observado": "Valor encontrado na base.",
            "valor_esperado": "Valor esperado pela regra.",
            "detalhe": "Explicação do resultado e do tratamento dado.",
        },
    },
}

RELACIONAMENTOS = [
    # (tabela filha, colunas, tabela pai, colunas, nome da constraint)
    ("passos_gold.fato_aluno_ano", ["id_aluno"], "passos_gold.dim_aluno", ["id_aluno"], "fk_fato_aluno_ano__dim_aluno"),
    ("passos_gold.fato_aluno_ano", ["estrutura_fases", "fase"], "passos_gold.dim_fase", ["estrutura_fases", "fase_num"], "fk_fato_aluno_ano__dim_fase"),
    ("passos_gold.fato_transicao_anual", ["id_aluno"], "passos_gold.dim_aluno", ["id_aluno"], "fk_fato_transicao__dim_aluno"),
    ("passos_gold.fato_historico_pedra", ["id_aluno"], "passos_gold.dim_aluno", ["id_aluno"], "fk_fato_historico_pedra__dim_aluno"),
]

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. Aplicação dos comentários, chaves e relacionamentos
# MAGIC
# MAGIC Antes de aplicar, o notebook confere se o dicionário cobre **exatamente** as colunas de cada tabela. Coluna sem descrição ou descrição de coluna que não existe interrompem a execução.

# COMMAND ----------

def texto_sql(texto: str) -> str:
    return texto.replace("\\", "\\\\").replace("'", "\\'")


for tabela, meta in DICIONARIO.items():
    colunas_reais = [campo.name for campo in spark.table(tabela).schema.fields]
    faltando = [c for c in colunas_reais if c not in meta["colunas"]]
    sobrando = [c for c in meta["colunas"] if c not in colunas_reais]
    assert not faltando and not sobrando, f"{tabela}: colunas sem descrição {faltando}; descrições sem coluna {sobrando}"

    spark.sql(f"COMMENT ON TABLE {tabela} IS '{texto_sql(meta['comentario'])}'")
    for coluna, descricao in meta["colunas"].items():
        spark.sql(f"ALTER TABLE {tabela} ALTER COLUMN {coluna} COMMENT '{texto_sql(descricao)}'")
    spark.sql(f"ALTER TABLE {tabela} SET TAGS ('projeto' = 'datathon_passos_magicos', 'camada' = 'gold')")
    print(f"{tabela}: {len(meta['colunas'])} colunas descritas")

# COMMAND ----------

# Chaves primárias (exigem colunas NOT NULL) e estrangeiras. São informativas: documentam o modelo e orientam o Genie nas junções.
for tabela, meta in DICIONARIO.items():
    chave = meta["chave_primaria"]
    for coluna in chave:
        spark.sql(f"ALTER TABLE {tabela} ALTER COLUMN {coluna} SET NOT NULL")
    nome_pk = "pk_" + tabela.split(".")[-1]
    spark.sql(f"ALTER TABLE {tabela} DROP CONSTRAINT IF EXISTS {nome_pk} CASCADE")
    spark.sql(f"ALTER TABLE {tabela} ADD CONSTRAINT {nome_pk} PRIMARY KEY ({', '.join(chave)})")

for filha, colunas_filha, pai, colunas_pai, nome_fk in RELACIONAMENTOS:
    spark.sql(f"ALTER TABLE {filha} DROP CONSTRAINT IF EXISTS {nome_fk}")
    spark.sql(f"ALTER TABLE {filha} ADD CONSTRAINT {nome_fk} FOREIGN KEY ({', '.join(colunas_filha)}) "
              f"REFERENCES {pai} ({', '.join(colunas_pai)})")
print("Chaves primárias e estrangeiras declaradas.")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. Dicionário como tabela

# COMMAND ----------

linhas = []
for tabela, meta in DICIONARIO.items():
    tipos = {campo.name: campo.dataType.simpleString() for campo in spark.table(tabela).schema.fields}
    for posicao, (coluna, descricao) in enumerate(meta["colunas"].items(), start=1):
        linhas.append((tabela, posicao, coluna, tipos[coluna], coluna in meta["chave_primaria"], descricao))

(spark.createDataFrame(linhas, "tabela string, posicao int, coluna string, tipo string, chave_primaria boolean, descricao string")
      .write.mode("overwrite").option("overwriteSchema", "true").saveAsTable("passos_gold.dicionario_dados"))
spark.sql("COMMENT ON TABLE passos_gold.dicionario_dados IS "
          "'Dicionário de dados da camada Gold. Grão: uma linha por tabela e coluna, com tipo, indicação de chave primária e descrição de negócio.'")
display(spark.sql("SELECT tabela, count(*) AS colunas_descritas FROM passos_gold.dicionario_dados GROUP BY tabela ORDER BY tabela"))

# COMMAND ----------

# MAGIC %md
# MAGIC ## 4. Metric view `passos_gold.metricas_pede`
# MAGIC
# MAGIC Uma *metric view* guarda a **fórmula** de cada métrica junto com as dimensões pelas quais ela pode ser analisada. O painel e o Genie passam a usar a mesma definição de "INDE médio", "% em fase" ou "taxa de permanência", em vez de cada consulta reescrever a conta.
# MAGIC
# MAGIC Consulta de exemplo: `SELECT ano, MEASURE(inde_medio), MEASURE(pct_em_fase) FROM passos_gold.metricas_pede GROUP BY ano`.

# COMMAND ----------

spark.sql("""
CREATE OR REPLACE VIEW passos_gold.metricas_pede
WITH METRICS
LANGUAGE YAML
AS $$
version: 1.1
comment: "Métricas oficiais do projeto Passos Mágicos (PEDE 2022 a 2025), calculadas sobre passos_gold.fato_aluno_ano. Grão de origem: aluno e ano."
source: passos_gold.fato_aluno_ano

dimensions:
  - name: ano
    expr: ano
    comment: "Ano de referência do PEDE."
  - name: fase_harmonizada_nome
    expr: fase_harmonizada_nome
    comment: "Fase na escala usada até 2024, comparável entre anos."
  - name: fase_harmonizada
    expr: fase_harmonizada
    comment: "Número da fase harmonizada (0 = Alfa), para ordenar."
  - name: etapa_ensino
    expr: etapa_ensino
    comment: "Agrupamento das fases: até o 6º ano, 7º ao 9º ano, ensino médio, universitários e formados."
  - name: genero
    expr: genero
    comment: "Gênero do aluno."
  - name: tipo_instituicao
    expr: tipo_instituicao
    comment: "Tipo da escola regular do aluno."
  - name: ingressante_no_ano
    expr: ingressante_no_ano
    comment: "Verdadeiro para novatos no ano, falso para veteranos."
  - name: pedra
    expr: pedra
    comment: "Pedra-conceito: Quartzo, Ágata, Ametista ou Topázio."
  - name: nivel_defasagem
    expr: nivel_defasagem
    comment: "Defasagem oficial: Em fase, Moderada ou Severa. Não comparável entre 2025 e os anos anteriores."
  - name: nivel_defasagem_harmonizado
    expr: nivel_defasagem_harmonizado
    comment: "Defasagem na régua usada até 2024, comparável entre anos."
  - name: faixa_ieg
    expr: faixa_ieg
    comment: "Faixa de engajamento."
  - name: prioridade_acompanhamento
    expr: prioridade_acompanhamento
    comment: "Prioridade de acompanhamento: Alta, Média ou Baixa."

measures:
  - name: alunos
    expr: COUNT(DISTINCT id_aluno)
    comment: "Quantidade de alunos distintos."
  - name: alunos_avaliados
    expr: COUNT(DISTINCT CASE WHEN avaliado THEN id_aluno END)
    comment: "Quantidade de alunos com INDE no ano."
  - name: inde_medio
    expr: AVG(inde)
    comment: "INDE médio dos alunos avaliados."
  - name: ida_medio
    expr: AVG(ida)
    comment: "IDA médio (desempenho acadêmico)."
  - name: ieg_medio
    expr: AVG(ieg)
    comment: "IEG médio (engajamento)."
  - name: iaa_medio
    expr: AVG(iaa)
    comment: "IAA médio (autoavaliação), só de quem respondeu."
  - name: ips_medio
    expr: AVG(ips)
    comment: "IPS médio (psicossocial)."
  - name: ipp_medio
    expr: AVG(ipp)
    comment: "IPP médio (psicopedagógico). Não existe em 2022."
  - name: ipv_medio
    expr: AVG(ipv)
    comment: "IPV médio (ponto de virada)."
  - name: ian_medio
    expr: AVG(ian)
    comment: "IAN médio (adequação de nível)."
  - name: pct_em_fase
    expr: AVG(CASE WHEN avaliado THEN CASE WHEN nivel_defasagem = 'Em fase' THEN 100.0 ELSE 0.0 END END)
    comment: "Percentual dos alunos avaliados que estão em fase pela régua oficial do ano. Não comparável entre 2025 e os anos anteriores."
  - name: pct_em_fase_harmonizado
    expr: AVG(CASE WHEN avaliado THEN CASE WHEN nivel_defasagem_harmonizado = 'Em fase' THEN 100.0 ELSE 0.0 END END)
    comment: "Percentual dos alunos avaliados que estão em fase pela régua usada até 2024 (comparável entre anos)."
  - name: pct_defasagem_severa
    expr: AVG(CASE WHEN avaliado THEN CASE WHEN nivel_defasagem = 'Severa' THEN 100.0 ELSE 0.0 END END)
    comment: "Percentual dos alunos avaliados com defasagem severa pela régua oficial do ano."
  - name: pct_quartzo
    expr: AVG(CASE WHEN avaliado THEN CASE WHEN pedra = 'Quartzo' THEN 100.0 ELSE 0.0 END END)
    comment: "Percentual dos alunos avaliados na Pedra Quartzo."
  - name: pct_topazio
    expr: AVG(CASE WHEN avaliado THEN CASE WHEN pedra = 'Topázio' THEN 100.0 ELSE 0.0 END END)
    comment: "Percentual dos alunos avaliados na Pedra Topázio."
  - name: taxa_permanencia
    expr: AVG(CASE WHEN avaliado AND presente_no_ano_seguinte IS NOT NULL AND fase_harmonizada <= 6 THEN CASE WHEN presente_no_ano_seguinte THEN 100.0 ELSE 0.0 END END)
    comment: "Percentual dos alunos avaliados das fases Alfa a 6 que aparecem na base do ano seguinte. Não se aplica a 2025."
  - name: pct_prioridade_alta
    expr: AVG(CASE WHEN avaliado THEN CASE WHEN prioridade_acompanhamento = '1. Alta' THEN 100.0 ELSE 0.0 END END)
    comment: "Percentual dos alunos avaliados com prioridade Alta de acompanhamento."
  - name: pct_autoavaliacao_respondida
    expr: AVG(CASE WHEN avaliado THEN CASE WHEN autoavaliacao_respondida THEN 100.0 ELSE 0.0 END END)
    comment: "Percentual dos alunos avaliados que responderam a autoavaliação."
$$
""")
display(spark.sql("""
SELECT ano,
       MEASURE(alunos)                  AS alunos,
       MEASURE(alunos_avaliados)        AS alunos_avaliados,
       round(MEASURE(inde_medio), 2)    AS inde_medio,
       round(MEASURE(pct_em_fase), 1)   AS pct_em_fase,
       round(MEASURE(pct_em_fase_harmonizado), 1) AS pct_em_fase_harmonizado,
       round(MEASURE(pct_topazio), 1)   AS pct_topazio,
       round(MEASURE(taxa_permanencia), 1) AS taxa_permanencia
FROM passos_gold.metricas_pede
GROUP BY ano
ORDER BY ano
"""))
