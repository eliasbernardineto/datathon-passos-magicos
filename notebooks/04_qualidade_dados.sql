-- Databricks notebook source
-- MAGIC %md
-- MAGIC # 04 · Qualidade dos dados
-- MAGIC
-- MAGIC **Objetivo:** deixar registrado, em uma tabela consultável (`passos_gold.qualidade_dados`), o resultado de cada verificação feita sobre a base. É a evidência de que os números do painel e do Genie podem ser rastreados e conferidos.
-- MAGIC
-- MAGIC Cada linha é uma verificação, com três resultados possíveis:
-- MAGIC
-- MAGIC * **OK** — a regra foi atendida;
-- MAGIC * **Alerta** — a regra não se aplica a 100% dos casos ou revela uma limitação conhecida da planilha, que foi tratada e documentada;
-- MAGIC * **Falha** — algo que invalida as análises e precisa ser corrigido antes de usar os dados.
-- MAGIC
-- MAGIC As verificações estão agrupadas em: reconciliação entre camadas, chaves, domínios, regras de negócio, vínculo entre anos, completude e correções aplicadas.

-- COMMAND ----------

USE CATALOG workspace;

-- COMMAND ----------

CREATE OR REPLACE TABLE passos_gold.qualidade_dados AS

-- ───────────── Reconciliação entre camadas ─────────────
SELECT 'R01' AS id_verificacao, 'Reconciliação' AS grupo, 'passos_silver.pede_padronizado' AS tabela,
       'Linhas da Silver padronizada = soma das linhas das quatro abas na Bronze' AS verificacao,
       CASE WHEN s.n = b.n THEN 'OK' ELSE 'Falha' END AS resultado,
       CAST(s.n AS STRING) AS valor_observado, CAST(b.n AS STRING) AS valor_esperado,
       'Nenhuma linha da planilha é perdida ou duplicada na padronização.' AS detalhe
FROM (SELECT count(*) AS n FROM passos_silver.pede_padronizado) s
CROSS JOIN (SELECT (SELECT count(*) FROM passos_bronze.pede_2022) + (SELECT count(*) FROM passos_bronze.pede_2023)
                 + (SELECT count(*) FROM passos_bronze.pede_2024) + (SELECT count(*) FROM passos_bronze.pede_2025) AS n) b

UNION ALL
SELECT 'R02', 'Reconciliação', 'passos_silver.aluno_ano',
       'Linhas de aluno_ano = linhas padronizadas menos os registros duplicados na origem',
       CASE WHEN a.n = p.n - d.n THEN 'OK' ELSE 'Falha' END,
       CAST(a.n AS STRING), CAST(p.n - d.n AS STRING),
       concat('Registros duplicados removidos: ', CAST(d.n AS STRING), ' (mesmo aluno em duas linhas da aba de 2025).')
FROM (SELECT count(*) AS n FROM passos_silver.aluno_ano) a
CROSS JOIN (SELECT count(*) AS n FROM passos_silver.pede_padronizado) p
CROSS JOIN (SELECT count(*) AS n FROM passos_silver.depara_ra_2025 WHERE NOT registro_principal) d

UNION ALL
SELECT 'R03', 'Reconciliação', 'passos_gold.fato_aluno_ano',
       'Linhas da tabela principal da Gold = linhas de aluno_ano na Silver',
       CASE WHEN g.n = s.n THEN 'OK' ELSE 'Falha' END, CAST(g.n AS STRING), CAST(s.n AS STRING),
       'A Gold não filtra alunos: quem não foi avaliado continua na tabela, com indicadores nulos.'
FROM (SELECT count(*) AS n FROM passos_gold.fato_aluno_ano) g
CROSS JOIN (SELECT count(*) AS n FROM passos_silver.aluno_ano) s

UNION ALL
SELECT 'R04', 'Reconciliação', 'passos_bronze.controle_carga',
       'Arquivo de origem é a versão usada no projeto (SHA-256)',
       CASE WHEN max(arquivo_sha256) = '5012427bd235b7edf28746d771344c60481547c515b693e3771091b05b69fcd4'
             AND min(arquivo_sha256) = max(arquivo_sha256) THEN 'OK' ELSE 'Alerta' END,
       max(arquivo_sha256), '5012427bd235b7edf28746d771344c60481547c515b693e3771091b05b69fcd4',
       'Se o hash for outro, a planilha mudou no repositório da FIAP e os números das análises podem mudar.'
FROM passos_bronze.controle_carga

-- ───────────── Chaves ─────────────
UNION ALL
SELECT 'C01', 'Chaves', 'passos_gold.fato_aluno_ano',
       'Chave (id_aluno, ano) sem repetição',
       CASE WHEN count(*) = count(DISTINCT id_aluno, ano) THEN 'OK' ELSE 'Falha' END,
       CAST(count(*) - count(DISTINCT id_aluno, ano) AS STRING), '0', 'Quantidade de linhas com chave repetida.'
FROM passos_gold.fato_aluno_ano

UNION ALL
SELECT 'C02', 'Chaves', 'passos_gold.dim_aluno',
       'Chave id_aluno sem repetição',
       CASE WHEN count(*) = count(DISTINCT id_aluno) THEN 'OK' ELSE 'Falha' END,
       CAST(count(*) - count(DISTINCT id_aluno) AS STRING), '0', concat('Alunos distintos: ', CAST(count(DISTINCT id_aluno) AS STRING))
FROM passos_gold.dim_aluno

UNION ALL
SELECT 'C03', 'Chaves', 'passos_gold.fato_aluno_ano',
       'Todo id_aluno da tabela principal existe em dim_aluno',
       CASE WHEN count(*) = 0 THEN 'OK' ELSE 'Falha' END, CAST(count(*) AS STRING), '0', 'Linhas órfãs (sem cadastro do aluno).'
FROM passos_gold.fato_aluno_ano f
LEFT ANTI JOIN passos_gold.dim_aluno d ON d.id_aluno = f.id_aluno

-- ───────────── Domínios ─────────────
UNION ALL
SELECT 'D01', 'Domínios', 'passos_gold.fato_aluno_ano',
       'Indicadores e INDE entre 0 e 10',
       CASE WHEN count(*) = 0 THEN 'OK' ELSE 'Falha' END, CAST(count(*) AS STRING), '0',
       'Linhas com INDE, IAN, IDA, IEG, IAA, IPS, IPP ou IPV fora da escala.'
FROM passos_gold.fato_aluno_ano
WHERE NOT (coalesce(inde BETWEEN 0 AND 10, true) AND coalesce(ian BETWEEN 0 AND 10, true) AND coalesce(ida BETWEEN 0 AND 10, true)
       AND coalesce(ieg BETWEEN 0 AND 10, true) AND coalesce(iaa BETWEEN 0 AND 10, true) AND coalesce(ips BETWEEN 0 AND 10, true)
       AND coalesce(ipp BETWEEN 0 AND 10, true) AND coalesce(ipv BETWEEN 0 AND 10, true))

UNION ALL
SELECT 'D02', 'Domínios', 'passos_gold.fato_aluno_ano',
       'Gênero preenchido e padronizado (Feminino ou Masculino)',
       CASE WHEN count(*) = 0 THEN 'OK' ELSE 'Falha' END, CAST(count(*) AS STRING), '0', 'Linhas com gênero nulo ou fora do domínio.'
FROM passos_gold.fato_aluno_ano WHERE genero IS NULL OR genero NOT IN ('Feminino', 'Masculino')

UNION ALL
SELECT 'D03', 'Domínios', 'passos_gold.fato_aluno_ano',
       'Todo aluno avaliado tem Pedra, e a Pedra é uma das quatro',
       CASE WHEN count(*) = 0 THEN 'OK' ELSE 'Falha' END, CAST(count(*) AS STRING), '0', 'Alunos com INDE e sem Pedra válida.'
FROM passos_gold.fato_aluno_ano WHERE avaliado AND (pedra IS NULL OR pedra NOT IN ('Quartzo', 'Ágata', 'Ametista', 'Topázio'))

-- ───────────── Regras de negócio ─────────────
UNION ALL
SELECT 'N01', 'Regras de negócio', 'passos_silver.aluno_ano',
       'IAN segue a regra oficial da defasagem (>= 0: 10 · -1 ou -2: 5 · menor que -2: 2,5)',
       CASE WHEN count_if(ian <> CASE WHEN defasagem >= 0 THEN 10 WHEN defasagem >= -2 THEN 5 ELSE 2.5 END) = 0 THEN 'OK' ELSE 'Alerta' END,
       CAST(count_if(ian <> CASE WHEN defasagem >= 0 THEN 10 WHEN defasagem >= -2 THEN 5 ELSE 2.5 END) AS STRING), '0',
       concat('Linhas verificadas: ', CAST(count(*) AS STRING), '. A regra bate nos quatro anos, inclusive em 2025.')
FROM passos_silver.aluno_ano

UNION ALL
SELECT 'N02', 'Regras de negócio', 'passos_silver.aluno_ano',
       'Defasagem informada = fase menos fase ideal',
       CASE WHEN count_if(defasagem <> fase_num - fase_ideal_num) = 0 THEN 'OK' ELSE 'Alerta' END,
       CAST(count_if(defasagem <> fase_num - fase_ideal_num) AS STRING), '0',
       concat('Linhas em que a defasagem da planilha difere da conta: ',
              CAST(count_if(defasagem <> fase_num - fase_ideal_num AND ano = 2025 AND fase_ideal_num = 11) AS STRING),
              ' são de 2025 com fase ideal igual à Casa Mágica, onde a planilha calcula a defasagem pela idade. Em ',
              CAST(count_if(defasagem <> fase_num - fase_ideal_num AND defasagem >= 0) AS STRING),
              ' delas a planilha indica aluno em fase (IAN 10). Mantém-se o valor da planilha.')
FROM passos_silver.aluno_ano

UNION ALL
SELECT concat('N03-', CAST(ano AS STRING)), 'Regras de negócio', 'passos_silver.aluno_ano',
       concat('INDE de ', CAST(ano AS STRING), ' reproduzido pela fórmula padrão (diferença menor que 0,05)'),
       CASE WHEN avg(CASE WHEN abs(inde - (ian * 0.1 + ida * 0.2 + ieg * 0.2 + iaa * 0.1 + ips * 0.1 + ipp * 0.1 + ipv * 0.2)) < 0.05 THEN 1.0 ELSE 0.0 END) >= 0.999 THEN 'OK' ELSE 'Alerta' END,
       concat(CAST(round(100 * avg(CASE WHEN abs(inde - (ian * 0.1 + ida * 0.2 + ieg * 0.2 + iaa * 0.1 + ips * 0.1 + ipp * 0.1 + ipv * 0.2)) < 0.05 THEN 1.0 ELSE 0.0 END), 1) AS STRING), '%'),
       '100%',
       concat('Alunos avaliados fora da Casa Mágica: ', CAST(count(*) AS STRING), '. Confirma pesos e que o IAA zero entrou na conta como zero.')
FROM passos_silver.aluno_ano
WHERE inde IS NOT NULL AND ano >= 2023 AND NOT (ano = 2025 AND fase_num = 11)
GROUP BY ano

UNION ALL
SELECT 'N04', 'Regras de negócio', 'passos_silver.aluno_ano',
       'INDE da Casa Mágica (2025) reproduzido pela fórmula padrão',
       'Alerta',
       concat(CAST(round(100 * avg(CASE WHEN abs(inde - (ian * 0.1 + ida * 0.2 + ieg * 0.2 + iaa * 0.1 + ips * 0.1 + ipp * 0.1 + ipv * 0.2)) < 0.05 THEN 1.0 ELSE 0.0 END), 1) AS STRING), '%'),
       'não se aplica',
       concat('Alunos: ', CAST(count(*) AS STRING), '. A Casa Mágica usa fórmula própria com ITP e OE, que não estão na planilha. O INDE desses alunos é mantido como informado.')
FROM passos_silver.aluno_ano
WHERE inde IS NOT NULL AND ano = 2025 AND fase_num = 11

UNION ALL
SELECT 'N05', 'Regras de negócio', 'passos_silver.aluno_ano',
       'INDE de 2022 não pode ser conferido pela fórmula',
       'Alerta', 'IPP ausente', 'não se aplica',
       concat('A aba de 2022 não traz o IPP. O IPP implícito na fórmula fica entre 0 e 10 em ',
              CAST(round(100 * avg(CASE WHEN (inde - (ian * 0.1 + ida * 0.2 + ieg * 0.2 + iaa * 0.1 + ips * 0.1 + ipv * 0.2)) / 0.1 BETWEEN -0.1 AND 10.1 THEN 1.0 ELSE 0.0 END), 1) AS STRING),
              '% dos alunos, o que é coerente com a fórmula padrão.')
FROM passos_silver.aluno_ano
WHERE ano = 2022

UNION ALL
SELECT concat('N06-', CAST(ano AS STRING)), 'Regras de negócio', 'passos_silver.aluno_ano',
       concat('Pedra de ', CAST(ano AS STRING), ' coerente com os cortes 6, 7 e 8 do INDE'),
       CASE WHEN avg(CASE WHEN pedra = CASE WHEN inde < 6 THEN 'Quartzo' WHEN inde < 7 THEN 'Ágata' WHEN inde < 8 THEN 'Ametista' ELSE 'Topázio' END THEN 1.0 ELSE 0.0 END) >= 0.995 THEN 'OK' ELSE 'Alerta' END,
       concat(CAST(round(100 * avg(CASE WHEN pedra = CASE WHEN inde < 6 THEN 'Quartzo' WHEN inde < 7 THEN 'Ágata' WHEN inde < 8 THEN 'Ametista' ELSE 'Topázio' END THEN 1.0 ELSE 0.0 END), 1) AS STRING), '%'),
       '100%',
       'Os documentos de metodologia citam outras faixas (média e desvio-padrão do ano). Em 2022 a planilha usou 6,02, 7,04 e 8,05. A Pedra da planilha é sempre mantida.'
FROM passos_silver.aluno_ano
WHERE inde IS NOT NULL
GROUP BY ano

-- ───────────── Vínculo entre anos ─────────────
UNION ALL
SELECT 'V01', 'Vínculo entre anos', 'passos_silver.depara_ra_2025',
       'Alunos de 2025 com INDE de 2024 informado que foram ligados ao RA histórico',
       CASE WHEN v.n = t.n THEN 'OK' ELSE 'Alerta' END, CAST(v.n AS STRING), CAST(t.n AS STRING),
       'Chave: INDE de 2024 + data de nascimento, aceito apenas quando há um único candidato na aba de 2024.'
FROM (SELECT count(*) AS n FROM passos_silver.depara_ra_2025) v
CROSS JOIN (SELECT count(*) AS n FROM passos_silver.pede_padronizado WHERE ano = 2025 AND hist_inde_2024 IS NOT NULL) t

UNION ALL
SELECT 'V02', 'Vínculo entre anos', 'passos_silver.depara_ra_2025',
       'Conferência independente do vínculo: gênero e Pedra de 2024 (não usados na chave) coincidem',
       CASE WHEN min(CASE WHEN confere_genero AND confere_pedra_2024 THEN 1 ELSE 0 END) = 1 THEN 'OK' ELSE 'Alerta' END,
       concat(CAST(round(100 * avg(CASE WHEN confere_genero THEN 1.0 ELSE 0.0 END), 1) AS STRING), '% gênero · ',
              CAST(round(100 * avg(CASE WHEN confere_pedra_2024 THEN 1.0 ELSE 0.0 END), 1) AS STRING), '% Pedra · ',
              CAST(round(100 * avg(CASE WHEN confere_ano_ingresso THEN 1.0 ELSE 0.0 END), 1) AS STRING), '% ano de ingresso'),
       '100%', 'O ano de ingresso pode divergir porque as abas de 2024 e 2025 o truncam em 2021.'
FROM passos_silver.depara_ra_2025

UNION ALL
SELECT 'V03', 'Vínculo entre anos', 'passos_silver.aluno_ano',
       'RA de 2025 usado como chave entre anos (erro que o de-para evita)',
       'Alerta',
       concat(CAST(round(100 * avg(CASE WHEN a.ano_nascimento = b.ano_nascimento THEN 1.0 ELSE 0.0 END), 1) AS STRING), '%'),
       'acima de 98%',
       concat('Percentual de RAs iguais em 2024 e 2025 com o mesmo ano de nascimento (', CAST(count(*) AS STRING),
              ' RAs em comum). Entre 2022, 2023 e 2024 esse percentual passa de 98%. Prova de que o RA de 2025 foi renumerado.')
FROM (SELECT ra_origem, ano_nascimento FROM passos_silver.pede_padronizado WHERE ano = 2024) a
JOIN (SELECT ra_origem, ano_nascimento FROM passos_silver.pede_padronizado WHERE ano = 2025) b ON a.ra_origem = b.ra_origem

UNION ALL
SELECT 'V04', 'Vínculo entre anos', 'passos_silver.aluno_ano',
       'Veteranos de 2025 (ingresso antes de 2025) sem vínculo com o histórico',
       CASE WHEN count(*) = 0 THEN 'OK' ELSE 'Alerta' END, CAST(count(*) AS STRING), '0',
       'A aba de 2025 não traz INDE nem Pedra de anos anteriores para esses alunos. São tratados como alunos sem histórico avaliado.'
FROM passos_silver.aluno_ano
WHERE ano = 2025 AND NOT vinculado_ao_historico AND ano_ingresso < 2025

UNION ALL
SELECT 'V05', 'Vínculo entre anos', 'passos_silver.depara_ra_2025',
       'Alunos duplicados na aba de 2025',
       CASE WHEN count(*) = 0 THEN 'OK' ELSE 'Alerta' END, CAST(count(*) AS STRING), '0',
       concat('RAs de 2025 que apontam para um aluno já vinculado: ', coalesce(nullif(array_join(collect_list(ra_2025), ', '), ''), 'nenhum'), '. O primeiro registro foi mantido.')
FROM passos_silver.depara_ra_2025
WHERE NOT registro_principal

-- ───────────── Completude ─────────────
UNION ALL
SELECT concat('P01-', CAST(ano AS STRING)), 'Completude', 'passos_gold.fato_aluno_ano',
       concat('Alunos de ', CAST(ano AS STRING), ' sem INDE (não avaliados)'),
       CASE WHEN count_if(NOT avaliado) = 0 THEN 'OK' ELSE 'Alerta' END,
       CAST(count_if(NOT avaliado) AS STRING), '0',
       concat('De ', CAST(count(*) AS STRING), ' alunos. Fases harmonizadas dos não avaliados: ',
              coalesce(nullif(array_join(array_sort(collect_set(CASE WHEN NOT avaliado THEN fase_harmonizada_nome END)), ', '), ''), 'nenhuma'), '.')
FROM passos_gold.fato_aluno_ano
GROUP BY ano

UNION ALL
SELECT concat('P02-', CAST(ano AS STRING)), 'Completude', 'passos_gold.fato_aluno_ano',
       concat('Alunos avaliados de ', CAST(ano AS STRING), ' que não responderam a autoavaliação (IAA zero na origem)'),
       CASE WHEN try_divide(count_if(NOT autoavaliacao_respondida), count_if(avaliado)) < 0.05 THEN 'OK' ELSE 'Alerta' END,
       concat(CAST(count_if(NOT autoavaliacao_respondida) AS STRING), ' (', CAST(round(100 * try_divide(count_if(NOT autoavaliacao_respondida), count_if(avaliado)), 1) AS STRING), '%)'),
       'menos de 5%',
       'O INDE oficial contou zero para esses alunos, o que reduz o índice em cerca de 0,9 ponto. Na Gold o IAA deles fica nulo.'
FROM passos_gold.fato_aluno_ano
GROUP BY ano

UNION ALL
SELECT 'P03', 'Completude', 'passos_gold.fato_aluno_ano',
       'IPP disponível em 2022',
       'Alerta', concat(CAST(count(ipp) AS STRING), ' de ', CAST(count(*) AS STRING)), 'todos',
       'A aba de 2022 não tem a coluna IPP. Análises com IPP usam 2023 a 2025.'
FROM passos_gold.fato_aluno_ano WHERE ano = 2022

-- ───────────── Correções aplicadas ─────────────
UNION ALL
SELECT 'X01', 'Correções aplicadas', 'passos_silver.pede_padronizado',
       'Datas de nascimento de 2023 com dia e mês trocados, corrigidas',
       'Alerta', CAST(count_if(p23.flag_data_nascimento_corrigida) AS STRING), '0',
       concat('Validação com a aba de 2024 (mesmo RA): ',
              CAST(round(100 * avg(CASE WHEN p23.flag_data_nascimento_corrigida AND p24.ra_origem IS NOT NULL THEN CASE WHEN p23.data_nascimento = p24.data_nascimento THEN 1.0 ELSE 0.0 END END), 1) AS STRING),
              '% das datas corrigidas coincidem (antes da correção: 6,6%).')
FROM (SELECT * FROM passos_silver.pede_padronizado WHERE ano = 2023) p23
LEFT JOIN (SELECT ra_origem, data_nascimento FROM passos_silver.pede_padronizado WHERE ano = 2024) p24 ON p24.ra_origem = p23.ra_origem

UNION ALL
SELECT 'X02', 'Correções aplicadas', 'passos_silver.pede_padronizado',
       'Idades de 2023 que vieram como data e foram recalculadas',
       'Alerta', CAST(count_if(flag_idade_recalculada) AS STRING), '0',
       'Idade recalculada como 2023 menos o ano de nascimento.'
FROM passos_silver.pede_padronizado

UNION ALL
SELECT 'X03', 'Correções aplicadas', 'passos_silver.pede_padronizado',
       'Notas acima de 10 limitadas a 10',
       'Alerta', CAST(count_if(flag_nota_limitada_a_10) AS STRING), '0',
       'IAA de 10,002 em 2024 e IPV de 10,01 em 2023: arredondamento na origem.'
FROM passos_silver.pede_padronizado

UNION ALL
SELECT 'X04', 'Correções aplicadas', 'passos_gold.dim_aluno',
       'Alunos com ano de ingresso possivelmente anterior ao informado',
       'Alerta', CAST(count_if(ano_ingresso_pode_ser_anterior_a_2021) AS STRING), '0',
       'As abas de 2024 e 2025 registram 2021 para quem entrou em 2021 ou antes. Afeta alunos que só aparecem a partir de 2024.'
FROM passos_gold.dim_aluno

UNION ALL
SELECT 'X05', 'Correções aplicadas', 'passos_gold.dim_aluno',
       'Alunos com gênero diferente entre as abas',
       'Alerta', CAST(count_if(genero_divergente_entre_anos) AS STRING), '0',
       'Vale o gênero da aba mais recente.'
FROM passos_gold.dim_aluno;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC ## Resultado das verificações

-- COMMAND ----------

SELECT resultado, count(*) AS qtd_verificacoes
FROM passos_gold.qualidade_dados
GROUP BY resultado
ORDER BY resultado;

-- COMMAND ----------

SELECT id_verificacao, grupo, verificacao, resultado, valor_observado, valor_esperado, detalhe
FROM passos_gold.qualidade_dados
ORDER BY id_verificacao;
