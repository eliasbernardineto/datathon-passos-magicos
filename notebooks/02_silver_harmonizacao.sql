-- Databricks notebook source
-- MAGIC %md
-- MAGIC # 02 · Silver — padronização e harmonização entre os anos
-- MAGIC
-- MAGIC **Objetivo:** transformar as quatro abas (2022 a 2025), que têm colunas, códigos e formatos diferentes, em uma única tabela comparável: `passos_silver.aluno_ano` (uma linha por aluno e por ano).
-- MAGIC
-- MAGIC **O que esta camada resolve**
-- MAGIC
-- MAGIC | # | Problema encontrado na planilha | Tratamento |
-- MAGIC |---|---|---|
-- MAGIC | 1 | Nomes de coluna mudam a cada ano (`INDE 22`, `INDE 2023`, `Matem`/`Mat`, `Defas`/`Defasagem`) | Um único esquema para os quatro anos |
-- MAGIC | 2 | Números guardados como texto, com valores como `INCLUIR` | Conversão com `try_cast`: o que não é número vira nulo e fica registrado em `situacao_avaliacao` |
-- MAGIC | 3 | **O RA foi renumerado na aba de 2025** (o RA-1 de 2025 não é o RA-1 de 2022) | Tabela de-para `depara_ra_2025` e chave estável `id_aluno` |
-- MAGIC | 4 | **As fases mudaram em 2025** (de Alfa–Fase 8 para Alfa–Fase 13) | `fase_harmonizada` e `defasagem_harmonizada`, na escala usada até 2024 |
-- MAGIC | 5 | Em 2023, 399 datas de nascimento vieram com dia e mês trocados e a idade veio como data | Correção validada contra a aba de 2024 (98% de coincidência após a correção) |
-- MAGIC | 6 | `Ano ingresso` é truncado em 2021 nas abas de 2024 e 2025 | Usa-se o menor ano informado para o aluno em qualquer aba |
-- MAGIC | 7 | Categorias escritas de formas diferentes (`Menina`/`Feminino`, `Agata`/`Ágata`, tipos de escola) | Domínios únicos |
-- MAGIC | 8 | Notas acima de 10 (IAA 10,002 em 2024 e IPV 10,01 em 2023) | Limitadas a 10 |
-- MAGIC
-- MAGIC Nada é apagado: os valores originais continuam na Bronze, e cada ajuste deixa uma marca (`flag_...`).

-- COMMAND ----------

USE CATALOG workspace;

-- COMMAND ----------

CREATE SCHEMA IF NOT EXISTS passos_silver COMMENT 'Passos Mágicos · camada Silver: dados padronizados e harmonizados entre 2022 e 2025, uma linha por aluno e ano.';

-- COMMAND ----------

-- MAGIC %md
-- MAGIC ## 1. Funções de padronização
-- MAGIC
-- MAGIC Funções temporárias de SQL: valem só durante a execução e deixam cada regra escrita em um único lugar.

-- COMMAND ----------

CREATE OR REPLACE TEMPORARY FUNCTION pm_numero(texto STRING) RETURNS DOUBLE
RETURN try_cast(replace(trim(texto), ',', '.') AS DOUBLE);

CREATE OR REPLACE TEMPORARY FUNCTION pm_inteiro(texto STRING) RETURNS INT
RETURN try_cast(round(try_cast(replace(trim(texto), ',', '.') AS DOUBLE)) AS INT);

-- Indicadores e notas vão de 0 a 10. Valores levemente acima de 10 (arredondamento na origem) são limitados a 10.
CREATE OR REPLACE TEMPORARY FUNCTION pm_nota(texto STRING) RETURNS DOUBLE
RETURN CASE
         WHEN try_cast(replace(trim(texto), ',', '.') AS DOUBLE) IS NULL THEN NULL
         WHEN try_cast(replace(trim(texto), ',', '.') AS DOUBLE) > 10 THEN 10.0
         WHEN try_cast(replace(trim(texto), ',', '.') AS DOUBLE) < 0 THEN 0.0
         ELSE try_cast(replace(trim(texto), ',', '.') AS DOUBLE)
       END;

-- 'ALFA' -> 0 · 'FASE 3' -> 3 · '7E' -> 7 · '11A' -> 11 · 'Fase 2 (5º e 6º ano)' -> 2
CREATE OR REPLACE TEMPORARY FUNCTION pm_fase_num(fase STRING) RETURNS INT
RETURN CASE
         WHEN fase IS NULL THEN NULL
         WHEN upper(trim(fase)) LIKE 'ALFA%' THEN 0
         ELSE try_cast(nullif(regexp_extract(fase, '([0-9]+)', 1), '') AS INT)
       END;

CREATE OR REPLACE TEMPORARY FUNCTION pm_pedra(pedra STRING) RETURNS STRING
RETURN CASE upper(translate(trim(pedra), 'ÁÀÂÃáàâã', 'AAAAaaaa'))
         WHEN 'QUARTZO' THEN 'Quartzo'
         WHEN 'AGATA' THEN 'Ágata'
         WHEN 'AMETISTA' THEN 'Ametista'
         WHEN 'TOPAZIO' THEN 'Topázio'
       END;

CREATE OR REPLACE TEMPORARY FUNCTION pm_genero(genero STRING) RETURNS STRING
RETURN CASE
         WHEN lower(trim(genero)) IN ('menina', 'feminino') THEN 'Feminino'
         WHEN lower(trim(genero)) IN ('menino', 'masculino') THEN 'Masculino'
       END;

-- Em 2022 a planilha traz o nome da rede parceira (Rede Decisão, Escola JP II) em vez do tipo de escola.
CREATE OR REPLACE TEMPORARY FUNCTION pm_tipo_instituicao(instituicao STRING) RETURNS STRING
RETURN CASE
         WHEN instituicao IS NULL THEN NULL
         WHEN lower(trim(instituicao)) IN ('escola pública', 'pública') THEN 'Pública'
         WHEN lower(trim(instituicao)) IN ('rede decisão', 'escola jp ii')
           OR lower(instituicao) LIKE '%apadrinhamento%'
           OR lower(instituicao) LIKE '%bolsa 100%'
           OR lower(instituicao) LIKE '%empresa parceira%' THEN 'Privada com bolsa ou parceria'
         WHEN lower(trim(instituicao)) = 'privada' THEN 'Privada'
         ELSE 'Outra situação'
       END;

CREATE OR REPLACE TEMPORARY FUNCTION pm_sim_nao(texto STRING) RETURNS BOOLEAN
RETURN CASE WHEN lower(trim(texto)) = 'sim' THEN true WHEN lower(trim(texto)) IN ('não', 'nao') THEN false END;

-- 'Destaque: A sua boa entrega...' -> 'Destaque' · 'Melhorar: ...' -> 'Melhorar'
CREATE OR REPLACE TEMPORARY FUNCTION pm_destaque(texto STRING) RETURNS STRING
RETURN CASE WHEN texto LIKE 'Destaque%' THEN 'Destaque' WHEN texto LIKE 'Melhorar%' THEN 'Melhorar' END;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC ## 2. Um esquema único para as quatro abas
-- MAGIC
-- MAGIC Cada aba é lida da Bronze e convertida para as mesmas colunas, na mesma ordem. Colunas que não existem em um ano ficam nulas (por exemplo, o IPP não existe na aba de 2022).

-- COMMAND ----------

CREATE OR REPLACE TEMPORARY VIEW v_pede_2022 AS
SELECT
  2022                                              AS ano,
  ra                                                AS ra_origem,
  pm_inteiro(_linha_origem)                         AS linha_origem,
  pm_genero(genero)                                 AS genero,
  CAST(NULL AS DATE)                                AS data_nascimento,
  pm_inteiro(ano_nasc)                              AS ano_nascimento,
  pm_inteiro(idade_22)                              AS idade,
  pm_inteiro(ano_ingresso)                          AS ano_ingresso_informado,
  instituicao_de_ensino                             AS instituicao_ensino_original,
  pm_tipo_instituicao(instituicao_de_ensino)        AS tipo_instituicao,
  CAST(NULL AS STRING)                              AS escola,
  fase                                              AS fase_original,
  pm_fase_num(fase)                                 AS fase_num,
  CASE WHEN pm_fase_num(fase) = 0 THEN concat('ALFA ', turma) ELSE concat(CAST(pm_fase_num(fase) AS STRING), turma) END AS turma,
  fase_ideal                                        AS fase_ideal_original,
  pm_fase_num(fase_ideal)                           AS fase_ideal_num,
  pm_inteiro(defas)                                 AS defasagem,
  pm_numero(inde_22)                                AS inde,
  inde_22                                           AS inde_texto_origem,
  pm_pedra(pedra_22)                                AS pedra,
  pm_nota(ian) AS ian, pm_nota(ida) AS ida, pm_nota(ieg) AS ieg, pm_nota(iaa) AS iaa,
  pm_nota(ips) AS ips, CAST(NULL AS DOUBLE) AS ipp, pm_nota(ipv) AS ipv,
  pm_nota(matem) AS nota_matematica, pm_nota(portug) AS nota_portugues, pm_nota(ingles) AS nota_ingles,
  pm_inteiro(no_av)                                 AS qtd_avaliacoes,
  pm_sim_nao(atingiu_pv)                            AS atingiu_ponto_virada,
  pm_sim_nao(indicado)                              AS indicado_bolsa,
  rec_psicologia                                    AS recomendacao_psicologia,
  rec_av1 AS recomendacao_avaliador_1, rec_av2 AS recomendacao_avaliador_2,
  rec_av3 AS recomendacao_avaliador_3, rec_av4 AS recomendacao_avaliador_4,
  pm_destaque(destaque_ieg) AS destaque_ieg, pm_destaque(destaque_ida) AS destaque_ida, pm_destaque(destaque_ipv) AS destaque_ipv,
  pm_inteiro(cg) AS classificacao_geral, pm_inteiro(cf) AS classificacao_fase, pm_inteiro(ct) AS classificacao_turma,
  pm_pedra(pedra_20) AS hist_pedra_2020, pm_pedra(pedra_21) AS hist_pedra_2021,
  CAST(NULL AS STRING) AS hist_pedra_2022, CAST(NULL AS STRING) AS hist_pedra_2023, CAST(NULL AS STRING) AS hist_pedra_2024,
  CAST(NULL AS DOUBLE) AS hist_inde_2022, CAST(NULL AS DOUBLE) AS hist_inde_2023, CAST(NULL AS DOUBLE) AS hist_inde_2024,
  false                                             AS flag_idade_recalculada,
  false                                             AS flag_data_nascimento_corrigida,
  coalesce(pm_numero(iaa) > 10 OR pm_numero(ipv) > 10 OR pm_numero(ieg) > 10 OR pm_numero(ida) > 10 OR pm_numero(ips) > 10, false) AS flag_nota_limitada_a_10
FROM passos_bronze.pede_2022;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Aba 2023 — duas correções de data.** Nesta aba, 615 datas de nascimento vieram como texto no formato mês/dia/ano e 399 vieram como data do Excel **com dia e mês trocados** (o Excel leu `8/11/2015` como 8 de novembro). Comparando com a aba de 2024 para os mesmos alunos, as datas coincidem em 6,6% dos casos antes da correção e em 98,0% depois. Nas mesmas 399 linhas a idade veio como data (`1900-01-08` no lugar de `8`) e foi recalculada como 2023 menos o ano de nascimento.

-- COMMAND ----------

CREATE OR REPLACE TEMPORARY VIEW v_pede_2023 AS
WITH origem AS (
  SELECT *,
         CASE
           WHEN data_de_nasc LIKE '%/%' THEN to_date(try_to_timestamp(data_de_nasc, 'M/d/yyyy'))
           ELSE to_date(try_to_timestamp(concat(substr(data_de_nasc, 1, 4), '-', substr(data_de_nasc, 9, 2), '-', substr(data_de_nasc, 6, 2)), 'yyyy-MM-dd'))
         END AS data_nascimento_corrigida
  FROM passos_bronze.pede_2023
)
SELECT
  2023                                              AS ano,
  ra                                                AS ra_origem,
  pm_inteiro(_linha_origem)                         AS linha_origem,
  pm_genero(genero)                                 AS genero,
  data_nascimento_corrigida                         AS data_nascimento,
  year(data_nascimento_corrigida)                   AS ano_nascimento,
  coalesce(try_cast(idade AS INT), 2023 - year(data_nascimento_corrigida)) AS idade,
  pm_inteiro(ano_ingresso)                          AS ano_ingresso_informado,
  instituicao_de_ensino                             AS instituicao_ensino_original,
  pm_tipo_instituicao(instituicao_de_ensino)        AS tipo_instituicao,
  CAST(NULL AS STRING)                              AS escola,
  fase                                              AS fase_original,
  pm_fase_num(fase)                                 AS fase_num,
  turma                                             AS turma,
  fase_ideal                                        AS fase_ideal_original,
  pm_fase_num(fase_ideal)                           AS fase_ideal_num,
  pm_inteiro(defasagem)                             AS defasagem,
  pm_numero(inde_2023)                              AS inde,
  inde_2023                                         AS inde_texto_origem,
  pm_pedra(pedra_2023)                              AS pedra,
  pm_nota(ian) AS ian, pm_nota(ida) AS ida, pm_nota(ieg) AS ieg, pm_nota(iaa) AS iaa,
  pm_nota(ips) AS ips, pm_nota(ipp) AS ipp, pm_nota(ipv) AS ipv,
  pm_nota(mat) AS nota_matematica, pm_nota(por) AS nota_portugues, pm_nota(ing) AS nota_ingles,
  pm_inteiro(no_av)                                 AS qtd_avaliacoes,
  CAST(NULL AS BOOLEAN)                             AS atingiu_ponto_virada,
  CAST(NULL AS BOOLEAN)                             AS indicado_bolsa,
  CAST(NULL AS STRING)                              AS recomendacao_psicologia,
  CAST(NULL AS STRING) AS recomendacao_avaliador_1, CAST(NULL AS STRING) AS recomendacao_avaliador_2,
  CAST(NULL AS STRING) AS recomendacao_avaliador_3, CAST(NULL AS STRING) AS recomendacao_avaliador_4,
  CAST(NULL AS STRING) AS destaque_ieg, CAST(NULL AS STRING) AS destaque_ida, CAST(NULL AS STRING) AS destaque_ipv,
  CAST(NULL AS INT) AS classificacao_geral, CAST(NULL AS INT) AS classificacao_fase, CAST(NULL AS INT) AS classificacao_turma,
  pm_pedra(pedra_20) AS hist_pedra_2020, pm_pedra(pedra_21) AS hist_pedra_2021, pm_pedra(pedra_22) AS hist_pedra_2022,
  CAST(NULL AS STRING) AS hist_pedra_2023, CAST(NULL AS STRING) AS hist_pedra_2024,
  pm_numero(inde_22) AS hist_inde_2022, CAST(NULL AS DOUBLE) AS hist_inde_2023, CAST(NULL AS DOUBLE) AS hist_inde_2024,
  try_cast(idade AS INT) IS NULL                    AS flag_idade_recalculada,
  data_de_nasc NOT LIKE '%/%'                       AS flag_data_nascimento_corrigida,
  coalesce(pm_numero(iaa) > 10 OR pm_numero(ipv) > 10 OR pm_numero(ieg) > 10 OR pm_numero(ida) > 10 OR pm_numero(ips) > 10 OR pm_numero(ipp) > 10, false) AS flag_nota_limitada_a_10
FROM origem;

-- COMMAND ----------

CREATE OR REPLACE TEMPORARY VIEW v_pede_2024 AS
SELECT
  2024                                              AS ano,
  ra                                                AS ra_origem,
  pm_inteiro(_linha_origem)                         AS linha_origem,
  pm_genero(genero)                                 AS genero,
  to_date(try_to_timestamp(substr(data_de_nasc, 1, 10), 'yyyy-MM-dd')) AS data_nascimento,
  year(to_date(try_to_timestamp(substr(data_de_nasc, 1, 10), 'yyyy-MM-dd'))) AS ano_nascimento,
  pm_inteiro(idade)                                 AS idade,
  pm_inteiro(ano_ingresso)                          AS ano_ingresso_informado,
  instituicao_de_ensino                             AS instituicao_ensino_original,
  pm_tipo_instituicao(instituicao_de_ensino)        AS tipo_instituicao,
  escola                                            AS escola,
  fase                                              AS fase_original,
  pm_fase_num(fase)                                 AS fase_num,
  turma                                             AS turma,
  fase_ideal                                        AS fase_ideal_original,
  pm_fase_num(fase_ideal)                           AS fase_ideal_num,
  pm_inteiro(defasagem)                             AS defasagem,
  pm_numero(inde_2024)                              AS inde,
  inde_2024                                         AS inde_texto_origem,
  pm_pedra(pedra_2024)                              AS pedra,
  pm_nota(ian) AS ian, pm_nota(ida) AS ida, pm_nota(ieg) AS ieg, pm_nota(iaa) AS iaa,
  pm_nota(ips) AS ips, pm_nota(ipp) AS ipp, pm_nota(ipv) AS ipv,
  pm_nota(mat) AS nota_matematica, pm_nota(por) AS nota_portugues, pm_nota(ing) AS nota_ingles,
  pm_inteiro(no_av)                                 AS qtd_avaliacoes,
  CAST(NULL AS BOOLEAN)                             AS atingiu_ponto_virada,
  CAST(NULL AS BOOLEAN)                             AS indicado_bolsa,
  CAST(NULL AS STRING)                              AS recomendacao_psicologia,
  CAST(NULL AS STRING) AS recomendacao_avaliador_1, CAST(NULL AS STRING) AS recomendacao_avaliador_2,
  CAST(NULL AS STRING) AS recomendacao_avaliador_3, CAST(NULL AS STRING) AS recomendacao_avaliador_4,
  CAST(NULL AS STRING) AS destaque_ieg, CAST(NULL AS STRING) AS destaque_ida, CAST(NULL AS STRING) AS destaque_ipv,
  CAST(NULL AS INT) AS classificacao_geral, CAST(NULL AS INT) AS classificacao_fase, CAST(NULL AS INT) AS classificacao_turma,
  pm_pedra(pedra_20) AS hist_pedra_2020, pm_pedra(pedra_21) AS hist_pedra_2021, pm_pedra(pedra_22) AS hist_pedra_2022,
  pm_pedra(pedra_23) AS hist_pedra_2023, CAST(NULL AS STRING) AS hist_pedra_2024,
  pm_numero(inde_22) AS hist_inde_2022, pm_numero(inde_23) AS hist_inde_2023, CAST(NULL AS DOUBLE) AS hist_inde_2024,
  false                                             AS flag_idade_recalculada,
  false                                             AS flag_data_nascimento_corrigida,
  coalesce(pm_numero(iaa) > 10 OR pm_numero(ipv) > 10 OR pm_numero(ieg) > 10 OR pm_numero(ida) > 10 OR pm_numero(ips) > 10 OR pm_numero(ipp) > 10, false) AS flag_nota_limitada_a_10
FROM passos_bronze.pede_2024;

-- COMMAND ----------

CREATE OR REPLACE TEMPORARY VIEW v_pede_2025 AS
SELECT
  2025                                              AS ano,
  ra                                                AS ra_origem,
  pm_inteiro(_linha_origem)                         AS linha_origem,
  pm_genero(genero)                                 AS genero,
  to_date(try_to_timestamp(substr(data_de_nasc, 1, 10), 'yyyy-MM-dd')) AS data_nascimento,
  year(to_date(try_to_timestamp(substr(data_de_nasc, 1, 10), 'yyyy-MM-dd'))) AS ano_nascimento,
  pm_inteiro(idade)                                 AS idade,
  pm_inteiro(ano_ingresso)                          AS ano_ingresso_informado,
  instituicao_de_ensino                             AS instituicao_ensino_original,
  pm_tipo_instituicao(instituicao_de_ensino)        AS tipo_instituicao,
  escola                                            AS escola,
  fase                                              AS fase_original,
  pm_fase_num(fase)                                 AS fase_num,
  turma                                             AS turma,
  fase_ideal                                        AS fase_ideal_original,
  pm_fase_num(fase_ideal)                           AS fase_ideal_num,
  pm_inteiro(defasagem)                             AS defasagem,
  pm_numero(inde_2025)                              AS inde,
  inde_2025                                         AS inde_texto_origem,
  pm_pedra(pedra_2025)                              AS pedra,
  pm_nota(ian) AS ian, pm_nota(ida) AS ida, pm_nota(ieg) AS ieg, pm_nota(iaa) AS iaa,
  pm_nota(ips) AS ips, pm_nota(ipp) AS ipp, pm_nota(ipv) AS ipv,
  pm_nota(mat) AS nota_matematica, pm_nota(por) AS nota_portugues, pm_nota(ing) AS nota_ingles,
  pm_inteiro(no_av)                                 AS qtd_avaliacoes,
  CAST(NULL AS BOOLEAN)                             AS atingiu_ponto_virada,
  CAST(NULL AS BOOLEAN)                             AS indicado_bolsa,
  CAST(NULL AS STRING)                              AS recomendacao_psicologia,
  CAST(NULL AS STRING) AS recomendacao_avaliador_1, CAST(NULL AS STRING) AS recomendacao_avaliador_2,
  CAST(NULL AS STRING) AS recomendacao_avaliador_3, CAST(NULL AS STRING) AS recomendacao_avaliador_4,
  CAST(NULL AS STRING) AS destaque_ieg, CAST(NULL AS STRING) AS destaque_ida, CAST(NULL AS STRING) AS destaque_ipv,
  CAST(NULL AS INT) AS classificacao_geral, CAST(NULL AS INT) AS classificacao_fase, CAST(NULL AS INT) AS classificacao_turma,
  pm_pedra(pedra_20) AS hist_pedra_2020, pm_pedra(pedra_21) AS hist_pedra_2021, pm_pedra(pedra_22) AS hist_pedra_2022,
  pm_pedra(pedra_23) AS hist_pedra_2023, pm_pedra(pedra_24) AS hist_pedra_2024,
  pm_numero(inde_22) AS hist_inde_2022, pm_numero(inde_23) AS hist_inde_2023, pm_numero(inde_24) AS hist_inde_2024,
  false                                             AS flag_idade_recalculada,
  false                                             AS flag_data_nascimento_corrigida,
  coalesce(pm_numero(iaa) > 10 OR pm_numero(ipv) > 10 OR pm_numero(ieg) > 10 OR pm_numero(ida) > 10 OR pm_numero(ips) > 10 OR pm_numero(ipp) > 10, false) AS flag_nota_limitada_a_10
FROM passos_bronze.pede_2025;

-- COMMAND ----------

CREATE OR REPLACE TABLE passos_silver.pede_padronizado AS
SELECT * FROM v_pede_2022
UNION ALL SELECT * FROM v_pede_2023
UNION ALL SELECT * FROM v_pede_2024
UNION ALL SELECT * FROM v_pede_2025;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC ## 3. De-para do RA de 2025
-- MAGIC
-- MAGIC **O problema.** Nas abas de 2022, 2023 e 2024 o RA identifica a mesma pessoa (ano de nascimento igual em mais de 98% dos RAs em comum). Na aba de 2025 a numeração recomeça do 1: o `RA-1` de 2022 nasceu em 2003 e o `RA-1` de 2025 nasceu em 2017. Cruzar 2025 com os outros anos pelo RA junta pessoas diferentes.
-- MAGIC
-- MAGIC **A solução.** A aba de 2025 traz, para os veteranos, o INDE de 2024 (`INDE 24`). Esse valor, combinado com a data de nascimento, identifica o aluno na aba de 2024. O vínculo só é aceito quando existe **um único** candidato. Gênero, Pedra de 2024 e ano de ingresso não entram na chave: servem de conferência independente (colunas `confere_...`).
-- MAGIC
-- MAGIC Quando dois registros de 2025 apontam para o mesmo aluno de 2024 (linha duplicada na planilha), o primeiro é mantido como principal e o outro é marcado.

-- COMMAND ----------

CREATE OR REPLACE TABLE passos_silver.depara_ra_2025 AS
WITH alunos_2025 AS (
  SELECT ra_origem AS ra_2025, linha_origem, data_nascimento, genero, ano_ingresso_informado, hist_inde_2024, hist_pedra_2024
  FROM passos_silver.pede_padronizado
  WHERE ano = 2025 AND hist_inde_2024 IS NOT NULL
),
alunos_2024 AS (
  SELECT ra_origem AS ra_2024, data_nascimento, genero, ano_ingresso_informado, inde, pedra
  FROM passos_silver.pede_padronizado
  WHERE ano = 2024 AND inde IS NOT NULL
),
candidatos AS (
  SELECT a25.ra_2025,
         a25.linha_origem,
         a24.ra_2024,
         a25.genero = a24.genero                                 AS confere_genero,
         a25.hist_pedra_2024 = a24.pedra                         AS confere_pedra_2024,
         a25.ano_ingresso_informado = a24.ano_ingresso_informado AS confere_ano_ingresso,
         count(*) OVER (PARTITION BY a25.ra_2025)                AS qtd_candidatos_em_2024
  FROM alunos_2025 a25
  JOIN alunos_2024 a24
    ON a25.data_nascimento = a24.data_nascimento
   AND abs(a25.hist_inde_2024 - a24.inde) < 0.001
),
vinculos AS (
  SELECT *,
         count(*) OVER (PARTITION BY ra_2024)                               AS qtd_registros_2025_no_mesmo_aluno,
         row_number() OVER (PARTITION BY ra_2024 ORDER BY linha_origem)      AS ordem_no_mesmo_aluno
  FROM candidatos
  WHERE qtd_candidatos_em_2024 = 1
)
SELECT ra_2025,
       ra_2024                               AS ra_historico,
       'INDE de 2024 + data de nascimento'   AS metodo_vinculo,
       confere_genero,
       confere_pedra_2024,
       confere_ano_ingresso,
       qtd_registros_2025_no_mesmo_aluno > 1 AS flag_duplicado_em_2025,
       ordem_no_mesmo_aluno = 1              AS registro_principal
FROM vinculos;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC ## 4. Harmonização das fases
-- MAGIC
-- MAGIC Até 2024 o programa tinha as fases Alfa e 1 a 8 (mais a 9, de formados, em 2024). Em 2025 passou a ter Alfa e 1 a 13, com uma fase por ano escolar. Para comparar anos, cada fase de 2025 é levada à escala anterior:
-- MAGIC
-- MAGIC * **Fase em que o aluno está** → correspondência oficial do documento *PEDE – Pontos importantes 2025* (tabela "Correspondência das Fases 2024 x 2025").
-- MAGIC * **Fase ideal** → ano escolar do rótulo (por exemplo, "Fase 4 (6º ano)" de 2025 equivale à antiga "Fase 2 (5º e 6º ano)"). Na Casa Mágica (Fase 11), que cobre do 1º ao 3º ano do ensino médio, usa-se a idade.
-- MAGIC
-- MAGIC `defasagem_harmonizada` é a diferença entre as duas na escala antiga. Para 2022 a 2024 ela é igual à defasagem oficial. Para 2025 é uma **estimativa** de como a defasagem seria medida pela régua anterior, e serve para separar mudança real de mudança de método.

-- COMMAND ----------

CREATE OR REPLACE TABLE passos_silver.depara_fase_2025 AS
SELECT * FROM VALUES
  (0,  'Alfa',    '1º e 2º ano',            0, 0),
  (1,  'Fase 1',  '3º ano',                 0, 1),
  (2,  'Fase 2',  '4º ano',                 1, 1),
  (3,  'Fase 3',  '5º ano',                 2, 2),
  (4,  'Fase 4',  '6º ano',                 3, 2),
  (5,  'Fase 5',  '7º ano',                 4, 3),
  (6,  'Fase 6',  '8º ano',                 5, 3),
  (7,  'Fase 7',  '9º ano',                 5, 4),
  (8,  'Fase 8',  '1º ano do ensino médio', 6, 5),
  (9,  'Fase 9',  '2º ano do ensino médio', 6, 6),
  (10, 'Fase 10', '3º ano do ensino médio', 7, 7),
  (11, 'Fase 11', 'Casa Mágica (ensino médio técnico)', 7, CAST(NULL AS INT)),
  (12, 'Fase 12', 'Universitários',         8, 8),
  (13, 'Fase 13', 'Formados',               9, 9)
AS t(fase_2025, nome_fase_2025, ano_escolar_2025, fase_equivalente_ate_2024, fase_ideal_equivalente_ate_2024);

-- COMMAND ----------

-- MAGIC %md
-- MAGIC ## 5. Tabela final: `passos_silver.aluno_ano`
-- MAGIC
-- MAGIC Uma linha por aluno e ano, com a chave estável `id_aluno`:
-- MAGIC
-- MAGIC * alunos presentes em 2022, 2023 ou 2024 → o RA dessas abas (`RA-123`);
-- MAGIC * alunos de 2025 vinculados ao histórico → o RA antigo, obtido no de-para;
-- MAGIC * alunos que só existem em 2025 → `N25-` seguido do número do RA de 2025.

-- COMMAND ----------

CREATE OR REPLACE TABLE passos_silver.aluno_ano AS
WITH identificado AS (
  SELECT p.*,
         CASE
           WHEN p.ano < 2025 THEN p.ra_origem
           WHEN d.ra_historico IS NOT NULL THEN d.ra_historico
           ELSE concat('N25-', regexp_extract(p.ra_origem, '([0-9]+)', 1))
         END                                         AS id_aluno,
         coalesce(d.flag_duplicado_em_2025, false)   AS flag_duplicado_na_origem,
         CASE WHEN p.ano = 2025 THEN d.ra_historico IS NOT NULL END AS vinculado_ao_historico
  FROM passos_silver.pede_padronizado p
  LEFT JOIN passos_silver.depara_ra_2025 d
    ON p.ano = 2025 AND p.ra_origem = d.ra_2025
  WHERE coalesce(d.registro_principal, true)
),
consolidado AS (
  SELECT i.*,
         min(ano_ingresso_informado) OVER (PARTITION BY id_aluno)                                         AS ano_ingresso,
         min(ano) OVER (PARTITION BY id_aluno)                                                            AS primeiro_ano_na_base,
         max_by(genero, CASE WHEN genero IS NOT NULL THEN ano END) OVER (PARTITION BY id_aluno)           AS genero_consolidado,
         max_by(ano_nascimento, CASE WHEN ano_nascimento IS NOT NULL THEN ano END) OVER (PARTITION BY id_aluno) AS ano_nascimento_consolidado,
         max_by(data_nascimento, CASE WHEN data_nascimento IS NOT NULL THEN ano END) OVER (PARTITION BY id_aluno) AS data_nascimento_consolidada,
         size(collect_set(genero) OVER (PARTITION BY id_aluno)) > 1                                       AS flag_genero_divergente_entre_anos
  FROM identificado i
),
harmonizado AS (
  SELECT c.*,
         CASE WHEN c.ano = 2025 THEN f.fase_equivalente_ate_2024 ELSE c.fase_num END AS fase_harmonizada,
         CASE
           WHEN c.ano < 2025 THEN c.fase_ideal_num
           WHEN c.fase_ideal_num = 11 THEN CASE WHEN c.idade <= 15 THEN 5 WHEN c.idade = 16 THEN 6 ELSE 7 END
           ELSE fi.fase_ideal_equivalente_ate_2024
         END AS fase_ideal_harmonizada
  FROM consolidado c
  LEFT JOIN passos_silver.depara_fase_2025 f  ON c.ano = 2025 AND c.fase_num = f.fase_2025
  LEFT JOIN passos_silver.depara_fase_2025 fi ON c.ano = 2025 AND c.fase_ideal_num = fi.fase_2025
)
SELECT
  -- chaves
  id_aluno,
  ano,
  ra_origem,
  linha_origem,
  vinculado_ao_historico,
  -- perfil do aluno
  genero_consolidado                                   AS genero,
  ano_nascimento_consolidado                           AS ano_nascimento,
  data_nascimento_consolidada                          AS data_nascimento,
  idade,
  ano_ingresso,
  ano - ano_ingresso                                   AS anos_no_programa,
  ano_ingresso = ano                                   AS ingressante_no_ano,
  (ano_ingresso = 2021 AND primeiro_ano_na_base >= 2024) AS flag_ano_ingresso_truncado,
  instituicao_ensino_original,
  tipo_instituicao,
  escola,
  -- fase e turma
  fase_original,
  fase_num,
  turma,
  CASE WHEN ano = 2025 THEN 'Estrutura de 2025 (Alfa a Fase 13)' ELSE 'Estrutura até 2024 (Alfa a Fase 9)' END AS estrutura_fases,
  (ano = 2025 AND fase_num = 11) OR (ano = 2024 AND turma = '7E') AS casa_magica,
  fase_harmonizada,
  CASE
    WHEN fase_harmonizada = 0 THEN 'Alfa'
    WHEN fase_harmonizada = 8 THEN 'Fase 8 (universitários)'
    WHEN fase_harmonizada = 9 THEN 'Fase 9 (formados)'
    ELSE concat('Fase ', CAST(fase_harmonizada AS STRING))
  END                                                  AS fase_harmonizada_nome,
  CASE
    WHEN fase_harmonizada <= 2 THEN '1. Alfa a Fase 2 (até o 6º ano)'
    WHEN fase_harmonizada <= 4 THEN '2. Fases 3 e 4 (7º ao 9º ano)'
    WHEN fase_harmonizada <= 7 THEN '3. Fases 5 a 7 (ensino médio)'
    ELSE '4. Fases 8 e 9 (universitários e formados)'
  END                                                  AS etapa_ensino,
  fase_ideal_original,
  fase_ideal_num,
  fase_ideal_harmonizada,
  -- adequação de nível
  defasagem,
  CASE WHEN ian = 10 THEN 'Em fase' WHEN ian = 5 THEN 'Moderada' WHEN ian = 2.5 THEN 'Severa' END AS nivel_defasagem,
  fase_harmonizada - fase_ideal_harmonizada            AS defasagem_harmonizada,
  CASE
    WHEN fase_harmonizada - fase_ideal_harmonizada >= 0 THEN 'Em fase'
    WHEN fase_harmonizada - fase_ideal_harmonizada >= -2 THEN 'Moderada'
    WHEN fase_harmonizada - fase_ideal_harmonizada < -2 THEN 'Severa'
  END                                                  AS nivel_defasagem_harmonizado,
  -- resultado global
  inde,
  pedra,
  CASE pedra WHEN 'Quartzo' THEN 1 WHEN 'Ágata' THEN 2 WHEN 'Ametista' THEN 3 WHEN 'Topázio' THEN 4 END AS pedra_ordem,
  CASE
    WHEN inde IS NOT NULL THEN 'Avaliado'
    WHEN upper(inde_texto_origem) = 'INCLUIR' THEN 'Sem INDE (marcado INCLUIR na origem)'
    ELSE 'Sem INDE (não avaliado)'
  END                                                  AS situacao_avaliacao,
  -- indicadores, como na planilha (0 a 10)
  ian, ida, ieg, iaa, ips, ipp, ipv,
  nota_matematica, nota_portugues, nota_ingles,
  qtd_avaliacoes,
  -- campos que só existem em 2022
  atingiu_ponto_virada, indicado_bolsa, recomendacao_psicologia,
  recomendacao_avaliador_1, recomendacao_avaliador_2, recomendacao_avaliador_3, recomendacao_avaliador_4,
  destaque_ieg, destaque_ida, destaque_ipv,
  classificacao_geral, classificacao_fase, classificacao_turma,
  -- histórico que a própria aba informa
  hist_pedra_2020, hist_pedra_2021, hist_pedra_2022, hist_pedra_2023, hist_pedra_2024,
  hist_inde_2022, hist_inde_2023, hist_inde_2024,
  -- marcas de qualidade
  iaa = 0                                              AS flag_iaa_zero,
  flag_idade_recalculada,
  flag_data_nascimento_corrigida,
  flag_nota_limitada_a_10,
  flag_duplicado_na_origem,
  flag_genero_divergente_entre_anos
FROM harmonizado;
