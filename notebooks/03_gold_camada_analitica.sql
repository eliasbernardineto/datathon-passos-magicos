-- Databricks notebook source
-- MAGIC %md
-- MAGIC # 03 · Gold — camada analítica
-- MAGIC
-- MAGIC **Objetivo:** entregar poucas tabelas, largas e bem descritas, prontas para o AI/BI Dashboard e para o Genie. Quem consulta a Gold não precisa conhecer as regras de limpeza: elas já estão aplicadas.
-- MAGIC
-- MAGIC | Tabela | Grão (o que é uma linha) | Para que serve |
-- MAGIC |---|---|---|
-- MAGIC | `fato_aluno_ano` | um aluno em um ano | Tabela principal: perfil, fase, indicadores, Pedra, evolução em relação ao ano anterior, permanência e prioridade de acompanhamento |
-- MAGIC | `fato_transicao_anual` | um aluno entre dois anos seguidos | Trajetórias: quem subiu ou caiu de Pedra, variação de cada indicador |
-- MAGIC | `fato_historico_pedra` | um aluno em um ano, de 2020 a 2025 | Histórico de Pedras, incluindo 2020 e 2021, que só existem como colunas de histórico |
-- MAGIC | `dim_aluno` | um aluno | Cadastro consolidado e resumo da trajetória |
-- MAGIC | `dim_fase` | uma fase em uma estrutura de fases | Significado de cada fase antes e depois da mudança de 2025 |
-- MAGIC | `dim_indicador` | um indicador | Dicionário de negócio: o que mede, como é calculado, peso no INDE, cuidados |
-- MAGIC
-- MAGIC **Regras de negócio aplicadas nesta camada**
-- MAGIC
-- MAGIC 1. **Aluno avaliado** é o que tem INDE no ano. Universitários e formados de 2023 e 2024 aparecem na planilha sem INDE: continuam na tabela (contam como alunos), mas seus indicadores ficam nulos para não distorcer médias.
-- MAGIC 2. **IAA igual a zero não é nota, é questionário não respondido.** Pela tabela oficial de pontuação, o menor IAA possível de um questionário respondido é 2,5. Na Gold o `iaa` fica nulo nesses casos e `autoavaliacao_respondida` fica falso. O INDE oficial contou esses zeros, e isso é analisado no notebook 06.
-- MAGIC 3. **Comparações entre anos usam o mesmo aluno** (`id_aluno`) e, para fases, a escala harmonizada.
-- MAGIC 4. **Prioridade de acompanhamento**: pontuação transparente de 0 a 7 construída a partir do que aconteceu com os alunos de 2022 a 2024 no ano seguinte (ver seção 3).
-- MAGIC 5. **Percentuais são calculados sobre alunos avaliados** (em fase, Pedra, prioridade, permanência). Assim a população é a mesma em todos os anos: em 2023 e 2024 a planilha inclui universitários e formados, que não existem nas abas de 2022 e 2025.
-- MAGIC 6. **Categoria sem informação vira `Não informado`**, e não nulo (tipo de escola), para que nenhuma linha suma de um agrupamento.

-- COMMAND ----------

USE CATALOG workspace;

-- COMMAND ----------

CREATE SCHEMA IF NOT EXISTS passos_gold COMMENT 'Passos Mágicos · camada Gold: tabelas analíticas para o dashboard e para o Genie.';

-- COMMAND ----------

-- MAGIC %md
-- MAGIC ## 1. Dimensões de referência

-- COMMAND ----------

CREATE OR REPLACE TABLE passos_gold.dim_fase AS
SELECT * FROM VALUES
  ('Estrutura até 2024 (Alfa a Fase 9)', 0, 'Alfa',   '1º e 2º ano',            '7 a 8 anos',   0, 'Alfa',                    '1. Alfa a Fase 2 (até o 6º ano)',             'Padrão'),
  ('Estrutura até 2024 (Alfa a Fase 9)', 1, 'Fase 1', '3º e 4º ano',            '8 a 9 anos',   1, 'Fase 1',                  '1. Alfa a Fase 2 (até o 6º ano)',             'Padrão'),
  ('Estrutura até 2024 (Alfa a Fase 9)', 2, 'Fase 2', '5º e 6º ano',            '10 a 11 anos', 2, 'Fase 2',                  '1. Alfa a Fase 2 (até o 6º ano)',             'Padrão'),
  ('Estrutura até 2024 (Alfa a Fase 9)', 3, 'Fase 3', '7º e 8º ano',            '12 a 13 anos', 3, 'Fase 3',                  '2. Fases 3 e 4 (7º ao 9º ano)',               'Padrão'),
  ('Estrutura até 2024 (Alfa a Fase 9)', 4, 'Fase 4', '9º ano',                 '14 anos',      4, 'Fase 4',                  '2. Fases 3 e 4 (7º ao 9º ano)',               'Padrão'),
  ('Estrutura até 2024 (Alfa a Fase 9)', 5, 'Fase 5', '1º ano do ensino médio', '15 anos',      5, 'Fase 5',                  '3. Fases 5 a 7 (ensino médio)',               'Padrão'),
  ('Estrutura até 2024 (Alfa a Fase 9)', 6, 'Fase 6', '2º ano do ensino médio', '16 anos',      6, 'Fase 6',                  '3. Fases 5 a 7 (ensino médio)',               'Padrão'),
  ('Estrutura até 2024 (Alfa a Fase 9)', 7, 'Fase 7', '3º ano do ensino médio', '17 anos',      7, 'Fase 7',                  '3. Fases 5 a 7 (ensino médio)',               'Padrão'),
  ('Estrutura até 2024 (Alfa a Fase 9)', 8, 'Fase 8', 'Universitários',         '18 anos ou mais', 8, 'Fase 8 (universitários)', '4. Fases 8 e 9 (universitários e formados)', 'Universitários'),
  ('Estrutura até 2024 (Alfa a Fase 9)', 9, 'Fase 9', 'Formados',               CAST(NULL AS STRING), 9, 'Fase 9 (formados)', '4. Fases 8 e 9 (universitários e formados)', 'Sem INDE'),
  ('Estrutura de 2025 (Alfa a Fase 13)', 0,  'Alfa',    '1º e 2º ano',            '7 a 8 anos', 0, 'Alfa',   '1. Alfa a Fase 2 (até o 6º ano)', 'Padrão'),
  ('Estrutura de 2025 (Alfa a Fase 13)', 1,  'Fase 1',  '3º ano',                 '8 anos',     0, 'Alfa',   '1. Alfa a Fase 2 (até o 6º ano)', 'Padrão'),
  ('Estrutura de 2025 (Alfa a Fase 13)', 2,  'Fase 2',  '4º ano',                 '9 anos',     1, 'Fase 1', '1. Alfa a Fase 2 (até o 6º ano)', 'Padrão'),
  ('Estrutura de 2025 (Alfa a Fase 13)', 3,  'Fase 3',  '5º ano',                 '10 anos',    2, 'Fase 2', '1. Alfa a Fase 2 (até o 6º ano)', 'Padrão'),
  ('Estrutura de 2025 (Alfa a Fase 13)', 4,  'Fase 4',  '6º ano',                 '11 anos',    3, 'Fase 3', '2. Fases 3 e 4 (7º ao 9º ano)',   'Padrão'),
  ('Estrutura de 2025 (Alfa a Fase 13)', 5,  'Fase 5',  '7º ano',                 '12 anos',    4, 'Fase 4', '2. Fases 3 e 4 (7º ao 9º ano)',   'Padrão'),
  ('Estrutura de 2025 (Alfa a Fase 13)', 6,  'Fase 6',  '8º ano',                 '13 anos',    5, 'Fase 5', '3. Fases 5 a 7 (ensino médio)',   'Padrão'),
  ('Estrutura de 2025 (Alfa a Fase 13)', 7,  'Fase 7',  '9º ano',                 '14 anos',    5, 'Fase 5', '3. Fases 5 a 7 (ensino médio)',   'Padrão'),
  ('Estrutura de 2025 (Alfa a Fase 13)', 8,  'Fase 8',  '1º ano do ensino médio', '15 anos',    6, 'Fase 6', '3. Fases 5 a 7 (ensino médio)',   'Padrão'),
  ('Estrutura de 2025 (Alfa a Fase 13)', 9,  'Fase 9',  '2º ano do ensino médio', '16 anos',    6, 'Fase 6', '3. Fases 5 a 7 (ensino médio)',   'Padrão'),
  ('Estrutura de 2025 (Alfa a Fase 13)', 10, 'Fase 10', '3º ano do ensino médio', '17 anos',    7, 'Fase 7', '3. Fases 5 a 7 (ensino médio)',   'Padrão'),
  ('Estrutura de 2025 (Alfa a Fase 13)', 11, 'Fase 11', 'Casa Mágica (ensino médio técnico)', '15 a 17 anos', 7, 'Fase 7', '3. Fases 5 a 7 (ensino médio)', 'Casa Mágica'),
  ('Estrutura de 2025 (Alfa a Fase 13)', 12, 'Fase 12', 'Universitários',         '18 anos ou mais', 8, 'Fase 8 (universitários)', '4. Fases 8 e 9 (universitários e formados)', 'Universitários'),
  ('Estrutura de 2025 (Alfa a Fase 13)', 13, 'Fase 13', 'Formados',               CAST(NULL AS STRING), 9, 'Fase 9 (formados)', '4. Fases 8 e 9 (universitários e formados)', 'Sem INDE')
AS t(estrutura_fases, fase_num, fase_nome, ano_escolar, idade_ideal, fase_harmonizada, fase_harmonizada_nome, etapa_ensino, formula_inde);

-- COMMAND ----------

CREATE OR REPLACE TABLE passos_gold.dim_indicador AS
SELECT * FROM VALUES
  ('INDE', 'Índice de Desenvolvimento Educacional', 'Índice global', 'Calculado',
   'Nota única do aluno no ano, de 0 a 10. É a soma ponderada dos sete indicadores.',
   'Fórmula padrão: IAN x 0,1 + IDA x 0,2 + IEG x 0,2 + IAA x 0,1 + IPS x 0,1 + IPP x 0,1 + IPV x 0,2. Universitários: IAN x 0,1 + IDA x 0,4 + IEG x 0,2 + IAA x 0,1 + IPS x 0,2. Casa Mágica (2025): IDA x 0,5 + IEG x 0,1 + IAA x 0,1 + IPS x 0,1 + ITP x 0,1 + OE x 0,1.',
   CAST(NULL AS DOUBLE), '2022 a 2025',
   'Alunos sem INDE não foram avaliados (universitários e formados em 2023 e 2024). Autoavaliação não respondida entra como zero e reduz o INDE em cerca de 0,9 ponto.'),
  ('PEDRA', 'Pedra-conceito', 'Índice global', 'Calculado',
   'Classificação do aluno pelo INDE: Quartzo (mais baixo), Ágata, Ametista e Topázio (mais alto).',
   'Na planilha, de 2023 a 2025: Quartzo abaixo de 6, Ágata de 6 a 7, Ametista de 7 a 8, Topázio de 8 para cima. Em 2022 os cortes foram 6,02, 7,04 e 8,05 (média e desvio-padrão daquele ano).',
   CAST(NULL AS DOUBLE), '2020 a 2025 (2020 e 2021 só como histórico)',
   'Os documentos de metodologia mostram faixas diferentes das que classificam os alunos na planilha (em 2025: 6,2, 7,4 e 8,5). Use a Pedra que está na base.'),
  ('IAN', 'Indicador de Adequação de Nível', 'Acadêmica', 'Indicador de avaliação (registros administrativos)',
   'Mostra se o aluno está na fase esperada para a sua idade.',
   'Defasagem = fase em que o aluno está menos fase ideal. Defasagem maior ou igual a zero: IAN 10 (em fase). De -1 a -2: IAN 5 (moderada). Menor que -2: IAN 2,5 (severa).',
   0.10, '2022 a 2025',
   'Em 2025 as fases mudaram (uma fase por ano escolar). O IAN de 2025 não é comparável ao dos anos anteriores: use defasagem_harmonizada para comparar.'),
  ('IDA', 'Indicador de Desempenho Acadêmico', 'Acadêmica', 'Indicador de avaliação (provas internas)',
   'Notas do aluno nas provas da Passos Mágicos.',
   'Média das notas de Matemática, Português e Inglês (Inglês só existe a partir da Fase 3; na estrutura de 2025, a partir da Fase 4). Na Casa Mágica é a média do boletim escolar.',
   0.20, '2022 a 2025',
   'As provas mudam de dificuldade a cada fase. A nota de um aluno que avançou de fase não mede o mesmo conteúdo do ano anterior.'),
  ('IEG', 'Indicador de Engajamento', 'Acadêmica', 'Indicador de avaliação (registros de entrega)',
   'Entrega das lições de casa e participação em atividades e voluntariado.',
   'Soma das pontuações das tarefas realizadas dividida pelo número de tarefas.',
   0.20, '2022 a 2025',
   'É o indicador mais associado à permanência do aluno no programa no ano seguinte.'),
  ('IAA', 'Indicador de Autoavaliação', 'Psicossocial', 'Indicador de avaliação (questionário do aluno)',
   'Como o aluno se sente consigo, com os estudos, a família, os amigos, a Passos Mágicos e os professores.',
   'Seis perguntas, cada uma valendo até 1,667 ponto. O menor valor possível de um questionário respondido é 2,5.',
   0.10, '2022 a 2025',
   'Zero significa que o aluno não respondeu (190 casos em 2023). Na camada Gold esses casos ficam nulos e marcados em autoavaliacao_respondida.'),
  ('IPS', 'Indicador Psicossocial', 'Psicossocial', 'Indicador de conselho (psicólogas)',
   'Avaliação das psicólogas sobre o desenvolvimento emocional, comportamental e social do aluno.',
   'Soma das pontuações dos avaliadores dividida pelo número de avaliadores.',
   0.10, '2022 a 2025',
   'A média de 2023 (5,1) é bem menor que a dos outros anos (6,8 a 6,9), o que indica mudança de instrumento ou de critério naquele ano. Não compare 2023 com os demais em valor absoluto.'),
  ('IPP', 'Indicador Psicopedagógico', 'Psicopedagógica', 'Indicador de conselho (pedagogos e professores)',
   'Avaliação de educadores e psicopedagogos sobre o desenvolvimento cognitivo, emocional, comportamental e de socialização no aprendizado.',
   'Soma das avaliações pedagógicas dividida pelo número de avaliações.',
   0.10, '2023 a 2025',
   'Não existe na aba de 2022. Na Casa Mágica (2025) o INDE usa o ITP no lugar do IPP, e o ITP não está na base.'),
  ('IPV', 'Indicador do Ponto de Virada', 'Psicopedagógica', 'Indicador de conselho (pedagogos e professores)',
   'Avaliação sobre o aluno ter desenvolvido as aptidões para transformar a vida pela educação: integração à associação, desenvolvimento emocional e potencial acadêmico.',
   'Nota atribuída pelo conselho a partir do progresso acadêmico, do engajamento e do desenvolvimento emocional.',
   0.20, '2022 a 2025',
   'Em 2022 a planilha marca quem atingiu o Ponto de Virada: todos têm IPV de 8,375 ou mais. A marcação não existe de 2023 em diante.')
AS t(sigla, nome, dimensao, origem, o_que_mede, como_e_calculado, peso_no_inde_padrao, anos_disponiveis, cuidados_de_interpretacao);

-- COMMAND ----------

-- MAGIC %md
-- MAGIC ## 2. `dim_aluno`
-- MAGIC
-- MAGIC Cadastro consolidado de cada aluno. Gênero e nascimento usam a informação mais recente; o ano de ingresso usa o menor ano informado (as abas de 2024 e 2025 truncam o ingresso em 2021).

-- COMMAND ----------

CREATE OR REPLACE TABLE passos_gold.dim_aluno AS
SELECT
  id_aluno,
  max(genero)                                                        AS genero,
  max(ano_nascimento)                                                AS ano_nascimento,
  max(data_nascimento)                                               AS data_nascimento,
  min(ano_ingresso)                                                  AS ano_ingresso,
  bool_or(flag_ano_ingresso_truncado)                                AS ano_ingresso_pode_ser_anterior_a_2021,
  min(ano)                                                           AS primeiro_ano_na_base,
  max(ano)                                                           AS ultimo_ano_na_base,
  CAST(count(*) AS INT)                                              AS qtd_anos_na_base,
  array_join(array_sort(collect_list(CAST(ano AS STRING))), ', ')    AS anos_na_base,
  bool_or(ano = 2022)                                                AS presente_em_2022,
  bool_or(ano = 2023)                                                AS presente_em_2023,
  bool_or(ano = 2024)                                                AS presente_em_2024,
  bool_or(ano = 2025)                                                AS presente_em_2025,
  coalesce(max_by(tipo_instituicao, CASE WHEN tipo_instituicao IS NOT NULL THEN ano END), 'Não informado') AS tipo_instituicao_mais_recente,
  max_by(fase_harmonizada_nome, ano)                                 AS fase_harmonizada_mais_recente,
  min_by(inde, CASE WHEN inde IS NOT NULL THEN ano END)              AS primeiro_inde,
  max_by(inde, CASE WHEN inde IS NOT NULL THEN ano END)              AS ultimo_inde,
  min_by(pedra, CASE WHEN pedra IS NOT NULL THEN ano END)            AS primeira_pedra,
  max_by(pedra, CASE WHEN pedra IS NOT NULL THEN ano END)            AS ultima_pedra,
  CASE
    WHEN count(inde) < 2 THEN 'Menos de dois anos avaliados'
    WHEN max_by(pedra_ordem, CASE WHEN pedra IS NOT NULL THEN ano END) > min_by(pedra_ordem, CASE WHEN pedra IS NOT NULL THEN ano END) THEN 'Subiu de Pedra'
    WHEN max_by(pedra_ordem, CASE WHEN pedra IS NOT NULL THEN ano END) < min_by(pedra_ordem, CASE WHEN pedra IS NOT NULL THEN ano END) THEN 'Caiu de Pedra'
    ELSE 'Manteve a Pedra'
  END                                                                AS trajetoria_pedra,
  bool_or(flag_genero_divergente_entre_anos)                         AS genero_divergente_entre_anos
FROM passos_silver.aluno_ano
GROUP BY id_aluno;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC ## 3. `fato_aluno_ano` — tabela principal
-- MAGIC
-- MAGIC ### Prioridade de acompanhamento (pergunta 9)
-- MAGIC
-- MAGIC A pontuação foi calibrada com os 2.777 alunos avaliados de 2022 a 2024 (fases Alfa a 6), olhando o que aconteceu no ano seguinte: **não aparecer na base** (sinal de saída do programa) ou **ficar em Quartzo**.
-- MAGIC
-- MAGIC | Sinal | Pontos | Por que entra |
-- MAGIC |---|---|---|
-- MAGIC | IEG abaixo de 7 | 3 | 54,6% desses alunos não voltaram no ano seguinte (contra 14,8% de quem tem IEG de 9 a 10) |
-- MAGIC | IEG de 7 a menos de 8 | 2 | 34,1% não voltaram |
-- MAGIC | IEG de 8 a menos de 9 | 1 | 25,4% não voltaram |
-- MAGIC | IDA abaixo de 5 | 1 | 45,0% não voltaram |
-- MAGIC | IPV abaixo de 6,5 | 1 | 45,4% não voltaram |
-- MAGIC | Defasagem (harmonizada) de 2 fases ou mais | 1 | 38,5% não voltaram |
-- MAGIC | INDE caiu 0,5 ponto ou mais em relação ao ano anterior | 1 | 47,2% saíram ou ficaram em Quartzo |
-- MAGIC
-- MAGIC **Prioridade:** Alta = 4 pontos ou mais · Média = 2 ou 3 · Baixa = 0 ou 1.
-- MAGIC
-- MAGIC No histórico, os alunos de prioridade Alta eram 19% do total e concentraram 35% das saídas: 52% deles não voltaram no ano seguinte, contra 17% dos de prioridade Baixa. A validação completa, incluindo a comparação com um modelo estatístico, está nos notebooks 06 e 07.

-- COMMAND ----------

CREATE OR REPLACE TABLE passos_gold.fato_aluno_ano AS
WITH base AS (
  SELECT s.*,
         s.inde IS NOT NULL                                   AS avaliado,
         CASE WHEN s.inde IS NOT NULL AND s.iaa > 0 THEN s.iaa END AS iaa_valido
  FROM passos_silver.aluno_ano s
),
com_vizinhos AS (
  SELECT b.*,
         ant.id_aluno IS NOT NULL                             AS presente_no_ano_anterior,
         ant.inde                                             AS inde_ano_anterior,
         ant.pedra                                            AS pedra_ano_anterior,
         ant.pedra_ordem                                      AS pedra_ordem_ano_anterior,
         ant.ida                                              AS ida_ano_anterior,
         ant.ieg                                              AS ieg_ano_anterior,
         ant.iaa_valido                                       AS iaa_ano_anterior,
         ant.ips                                              AS ips_ano_anterior,
         ant.ipp                                              AS ipp_ano_anterior,
         ant.ipv                                              AS ipv_ano_anterior,
         ant.avaliado                                         AS avaliado_no_ano_anterior,
         ant.defasagem_harmonizada                            AS defasagem_harmonizada_ano_anterior,
         CASE WHEN b.ano < 2025 THEN prox.id_aluno IS NOT NULL END AS presente_no_ano_seguinte,
         prox.pedra                                           AS pedra_ano_seguinte,
         prox.inde                                            AS inde_ano_seguinte
  FROM base b
  LEFT JOIN base ant  ON ant.id_aluno  = b.id_aluno AND ant.ano  = b.ano - 1
  LEFT JOIN base prox ON prox.id_aluno = b.id_aluno AND prox.ano = b.ano + 1
),
pontuado AS (
  SELECT c.*,
         CASE WHEN NOT avaliado THEN NULL WHEN ieg < 7 THEN 3 WHEN ieg < 8 THEN 2 WHEN ieg < 9 THEN 1 ELSE 0 END AS pontos_engajamento,
         CASE WHEN NOT avaliado THEN NULL WHEN ida < 5 THEN 1 ELSE 0 END                                         AS ponto_desempenho,
         CASE WHEN NOT avaliado THEN NULL WHEN ipv < 6.5 THEN 1 ELSE 0 END                                       AS ponto_ponto_de_virada,
         CASE WHEN NOT avaliado THEN NULL WHEN defasagem_harmonizada <= -2 THEN 1 ELSE 0 END                     AS ponto_defasagem,
         CASE WHEN NOT avaliado THEN NULL WHEN inde - inde_ano_anterior <= -0.5 THEN 1 ELSE 0 END                AS ponto_queda_inde
  FROM com_vizinhos c
)
SELECT
  -- chaves
  id_aluno,
  ano,
  -- perfil
  genero,
  ano_nascimento,
  idade,
  ano_ingresso,
  anos_no_programa,
  ingressante_no_ano,
  coalesce(tipo_instituicao, 'Não informado')                 AS tipo_instituicao,
  escola,
  -- fase e turma
  fase_num                                                    AS fase,
  turma,
  estrutura_fases,
  fase_harmonizada,
  fase_harmonizada_nome,
  etapa_ensino,
  casa_magica,
  fase_harmonizada <= 7                                       AS publico_escolar,
  -- adequação de nível
  fase_ideal_num                                              AS fase_ideal,
  defasagem,
  nivel_defasagem,
  ian,
  defasagem_harmonizada,
  nivel_defasagem_harmonizado,
  -- resultado global
  avaliado,
  situacao_avaliacao,
  inde,
  pedra,
  pedra_ordem,
  -- indicadores (nulos quando o aluno não foi avaliado)
  CASE WHEN avaliado THEN ida END                             AS ida,
  CASE WHEN avaliado THEN ieg END                             AS ieg,
  iaa_valido                                                  AS iaa,
  CASE WHEN avaliado THEN iaa > 0 END                         AS autoavaliacao_respondida,
  CASE WHEN avaliado THEN ips END                             AS ips,
  CASE WHEN avaliado THEN ipp END                             AS ipp,
  CASE WHEN avaliado THEN ipv END                             AS ipv,
  CASE WHEN avaliado THEN nota_matematica END                 AS nota_matematica,
  CASE WHEN avaliado THEN nota_portugues END                  AS nota_portugues,
  CASE WHEN avaliado THEN nota_ingles END                     AS nota_ingles,
  -- faixas para leitura
  CASE WHEN NOT avaliado THEN NULL WHEN ieg < 7 THEN '1. Abaixo de 7' WHEN ieg < 8 THEN '2. De 7 a 8' WHEN ieg < 9 THEN '3. De 8 a 9' ELSE '4. De 9 a 10' END AS faixa_ieg,
  CASE WHEN NOT avaliado THEN NULL WHEN ida < 5 THEN '1. Abaixo de 5' WHEN ida < 7 THEN '2. De 5 a 7' ELSE '3. De 7 a 10' END AS faixa_ida,
  -- percepção x desempenho
  iaa_valido - ida                                            AS diferenca_iaa_ida,
  CASE
    WHEN NOT avaliado THEN NULL
    WHEN iaa_valido IS NULL THEN 'Autoavaliação não respondida'
    WHEN iaa_valido - ida >= 3 THEN 'Percepção muito acima do desempenho'
    WHEN iaa_valido - ida <= -1 THEN 'Percepção abaixo do desempenho'
    ELSE 'Percepção próxima do desempenho'
  END                                                         AS perfil_autoavaliacao,
  -- evolução em relação ao ano anterior (mesmo aluno)
  presente_no_ano_anterior,
  inde_ano_anterior,
  inde - inde_ano_anterior                                    AS variacao_inde,
  pedra_ano_anterior,
  CASE
    WHEN pedra_ordem IS NULL OR pedra_ordem_ano_anterior IS NULL THEN NULL
    WHEN pedra_ordem > pedra_ordem_ano_anterior THEN 'Subiu'
    WHEN pedra_ordem < pedra_ordem_ano_anterior THEN 'Caiu'
    ELSE 'Manteve'
  END                                                         AS movimento_pedra,
  CASE WHEN avaliado AND avaliado_no_ano_anterior THEN ida - ida_ano_anterior END        AS variacao_ida,
  CASE WHEN avaliado AND avaliado_no_ano_anterior THEN ieg - ieg_ano_anterior END        AS variacao_ieg,
  iaa_valido - iaa_ano_anterior                               AS variacao_iaa,
  CASE WHEN avaliado AND avaliado_no_ano_anterior THEN ips - ips_ano_anterior END        AS variacao_ips,
  CASE WHEN avaliado AND avaliado_no_ano_anterior THEN ipp - ipp_ano_anterior END        AS variacao_ipp,
  CASE WHEN avaliado AND avaliado_no_ano_anterior THEN ipv - ipv_ano_anterior END        AS variacao_ipv,
  defasagem_harmonizada - defasagem_harmonizada_ano_anterior  AS variacao_defasagem_harmonizada,
  -- permanência
  presente_no_ano_seguinte,
  pedra_ano_seguinte,
  inde_ano_seguinte,
  -- prioridade de acompanhamento
  pontos_engajamento + ponto_desempenho + ponto_ponto_de_virada + ponto_defasagem + ponto_queda_inde AS pontos_de_atencao,
  CASE
    WHEN NOT avaliado THEN NULL
    WHEN pontos_engajamento + ponto_desempenho + ponto_ponto_de_virada + ponto_defasagem + ponto_queda_inde >= 4 THEN '1. Alta'
    WHEN pontos_engajamento + ponto_desempenho + ponto_ponto_de_virada + ponto_defasagem + ponto_queda_inde >= 2 THEN '2. Média'
    ELSE '3. Baixa'
  END                                                         AS prioridade_acompanhamento,
  CASE WHEN avaliado THEN nullif(concat_ws(' · ',
         CASE WHEN ieg < 7 THEN 'engajamento (IEG) abaixo de 7' WHEN ieg < 8 THEN 'engajamento (IEG) entre 7 e 8' WHEN ieg < 9 THEN 'engajamento (IEG) entre 8 e 9' END,
         CASE WHEN ida < 5 THEN 'desempenho (IDA) abaixo de 5' END,
         CASE WHEN ipv < 6.5 THEN 'ponto de virada (IPV) abaixo de 6,5' END,
         CASE WHEN defasagem_harmonizada <= -2 THEN 'defasagem de 2 fases ou mais' END,
         CASE WHEN inde - inde_ano_anterior <= -0.5 THEN 'INDE caiu 0,5 ou mais' END), '') END AS sinais_de_atencao,
  -- campos que só existem em 2022
  atingiu_ponto_virada,
  indicado_bolsa,
  recomendacao_psicologia,
  -- rastreabilidade
  ra_origem,
  linha_origem
FROM pontuado;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC ## 4. `fato_transicao_anual`
-- MAGIC
-- MAGIC Uma linha para cada aluno **avaliado em dois anos seguidos**. Já traz os valores do ano de origem, os do ano de destino e a diferença, para que perguntas de trajetória não exijam cruzar a tabela principal com ela mesma.

-- COMMAND ----------

CREATE OR REPLACE TABLE passos_gold.fato_transicao_anual AS
SELECT
  o.id_aluno,
  o.ano                                                       AS ano_origem,
  d.ano                                                       AS ano_destino,
  concat(CAST(o.ano AS STRING), ' → ', CAST(d.ano AS STRING)) AS transicao,
  o.genero,
  o.tipo_instituicao,
  o.ingressante_no_ano                                        AS ingressante_no_ano_origem,
  o.fase_harmonizada                                          AS fase_harmonizada_origem,
  o.fase_harmonizada_nome                                     AS fase_harmonizada_nome_origem,
  d.fase_harmonizada                                          AS fase_harmonizada_destino,
  d.fase_harmonizada - o.fase_harmonizada                     AS fases_avancadas,
  o.etapa_ensino                                              AS etapa_ensino_origem,
  o.pedra                                                     AS pedra_origem,
  d.pedra                                                     AS pedra_destino,
  d.pedra_ordem - o.pedra_ordem                               AS pedras_avancadas,
  CASE WHEN d.pedra_ordem > o.pedra_ordem THEN 'Subiu' WHEN d.pedra_ordem < o.pedra_ordem THEN 'Caiu' ELSE 'Manteve' END AS movimento_pedra,
  o.inde AS inde_origem, d.inde AS inde_destino, d.inde - o.inde AS variacao_inde,
  o.ida  AS ida_origem,  d.ida  AS ida_destino,  d.ida  - o.ida  AS variacao_ida,
  o.ieg  AS ieg_origem,  d.ieg  AS ieg_destino,  d.ieg  - o.ieg  AS variacao_ieg,
  o.iaa  AS iaa_origem,  d.iaa  AS iaa_destino,  d.iaa  - o.iaa  AS variacao_iaa,
  o.ips  AS ips_origem,  d.ips  AS ips_destino,  d.ips  - o.ips  AS variacao_ips,
  o.ipp  AS ipp_origem,  d.ipp  AS ipp_destino,  d.ipp  - o.ipp  AS variacao_ipp,
  o.ipv  AS ipv_origem,  d.ipv  AS ipv_destino,  d.ipv  - o.ipv  AS variacao_ipv,
  o.defasagem_harmonizada                                     AS defasagem_harmonizada_origem,
  d.defasagem_harmonizada                                     AS defasagem_harmonizada_destino,
  d.defasagem_harmonizada - o.defasagem_harmonizada           AS variacao_defasagem_harmonizada,
  o.prioridade_acompanhamento                                 AS prioridade_acompanhamento_origem,
  o.recomendacao_psicologia                                   AS recomendacao_psicologia_origem
FROM passos_gold.fato_aluno_ano o
JOIN passos_gold.fato_aluno_ano d
  ON d.id_aluno = o.id_aluno AND d.ano = o.ano + 1
WHERE o.avaliado AND d.avaliado;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC ## 5. `fato_historico_pedra`
-- MAGIC
-- MAGIC Pedra de cada aluno de 2020 a 2025. Para 2022 em diante vale a Pedra da aba do próprio ano. Para 2020 e 2021, que não têm aba, vale a coluna de histórico informada na aba mais recente do aluno.

-- COMMAND ----------

CREATE OR REPLACE TABLE passos_gold.fato_historico_pedra AS
WITH do_proprio_ano AS (
  SELECT id_aluno, ano, pedra, 'Aba do próprio ano' AS origem_da_informacao, ano AS ano_da_aba
  FROM passos_silver.aluno_ano
  WHERE pedra IS NOT NULL
),
de_historico AS (
  SELECT id_aluno, 2020 AS ano, hist_pedra_2020 AS pedra, ano AS ano_da_aba FROM passos_silver.aluno_ano WHERE hist_pedra_2020 IS NOT NULL
  UNION ALL
  SELECT id_aluno, 2021, hist_pedra_2021, ano FROM passos_silver.aluno_ano WHERE hist_pedra_2021 IS NOT NULL
  UNION ALL
  SELECT id_aluno, 2022, hist_pedra_2022, ano FROM passos_silver.aluno_ano WHERE hist_pedra_2022 IS NOT NULL
  UNION ALL
  SELECT id_aluno, 2023, hist_pedra_2023, ano FROM passos_silver.aluno_ano WHERE hist_pedra_2023 IS NOT NULL
  UNION ALL
  SELECT id_aluno, 2024, hist_pedra_2024, ano FROM passos_silver.aluno_ano WHERE hist_pedra_2024 IS NOT NULL
),
historico_mais_recente AS (
  SELECT id_aluno, ano, max_by(pedra, ano_da_aba) AS pedra, 'Coluna de histórico de uma aba posterior' AS origem_da_informacao, max(ano_da_aba) AS ano_da_aba
  FROM de_historico
  GROUP BY id_aluno, ano
),
unido AS (
  SELECT * FROM do_proprio_ano
  UNION ALL
  SELECT h.* FROM historico_mais_recente h
  LEFT ANTI JOIN do_proprio_ano p ON p.id_aluno = h.id_aluno AND p.ano = h.ano
)
SELECT id_aluno,
       ano,
       pedra,
       CASE pedra WHEN 'Quartzo' THEN 1 WHEN 'Ágata' THEN 2 WHEN 'Ametista' THEN 3 WHEN 'Topázio' THEN 4 END AS pedra_ordem,
       origem_da_informacao,
       ano_da_aba
FROM unido;
