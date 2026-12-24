-- Databricks notebook source
-- MAGIC %md
-- MAGIC # 06 · Respostas às 11 perguntas de negócio
-- MAGIC
-- MAGIC Cada seção responde a uma pergunta do enunciado com consultas sobre a camada Gold. Depois de cada consulta há uma **Leitura**: o que o número diz, o que ele não permite afirmar e o que fazer com ele.
-- MAGIC
-- MAGIC **Convenções usadas em todas as consultas**
-- MAGIC
-- MAGIC * Médias e percentuais consideram apenas alunos avaliados (com INDE no ano). Em 2023 e 2024 a planilha traz também universitários e formados, sem INDE, que não existem nas abas de 2022 e 2025; incluí-los mudaria a população de um ano para o outro.
-- MAGIC * "Mesmos alunos" significa alunos presentes e avaliados em dois anos seguidos, identificados por `id_aluno`.
-- MAGIC * Fases são comparadas pela escala harmonizada (a que valia até 2024).
-- MAGIC * "Permanência" é o aluno aparecer na base do ano seguinte. É calculada para as fases Alfa a 6, porque quem conclui a Fase 7 sai da base por formatura.

-- COMMAND ----------

USE CATALOG workspace;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC ## 1. Adequação do nível educacional (IAN)
-- MAGIC *Qual é o perfil de defasagem e como evolui ao longo dos anos e das fases? Quantos alunos em cada nível? Há grupos prioritários?*

-- COMMAND ----------

-- 1a. Perfil de defasagem por ano, entre os alunos avaliados: régua oficial de cada ano e régua harmonizada (comparável)
SELECT ano,
       count(*)                                                                    AS alunos_avaliados,
       count_if(nivel_defasagem = 'Em fase')                                       AS em_fase,
       count_if(nivel_defasagem = 'Moderada')                                      AS moderada,
       count_if(nivel_defasagem = 'Severa')                                        AS severa,
       round(100 * avg(CASE WHEN nivel_defasagem = 'Em fase' THEN 1.0 ELSE 0.0 END), 1)             AS pct_em_fase_oficial,
       round(100 * avg(CASE WHEN nivel_defasagem = 'Severa' THEN 1.0 ELSE 0.0 END), 1)              AS pct_severa_oficial,
       round(100 * avg(CASE WHEN nivel_defasagem_harmonizado = 'Em fase' THEN 1.0 ELSE 0.0 END), 1) AS pct_em_fase_harmonizado,
       round(avg(ian), 2)                                                          AS ian_medio
FROM passos_gold.fato_aluno_ano
WHERE avaliado
GROUP BY ano
ORDER BY ano;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura.** Pela régua oficial de cada ano, a parcela de alunos avaliados em fase subiu de 30,1% (2022) para 41,6% (2023) e 49,3% (2024), e a defasagem severa caiu de 28 para 3 alunos. Em 2025 a série se quebra: 41,8% em fase e 74 alunos em defasagem severa. Antes de ler isso como piora, é preciso considerar que 2025 é o ano em que as fases foram redesenhadas. A última coluna mostra o mesmo ano pela régua anterior: 66,5% em fase.

-- COMMAND ----------

-- 1b. A queda de 2025 é real ou é efeito da nova régua? Mesmos alunos, 2024 e 2025
SELECT count(*)                                                                                        AS alunos_nos_dois_anos,
       round(100 * avg(CASE WHEN a24.nivel_defasagem = 'Em fase' THEN 1.0 ELSE 0.0 END), 1)             AS pct_em_fase_2024,
       round(100 * avg(CASE WHEN a25.nivel_defasagem = 'Em fase' THEN 1.0 ELSE 0.0 END), 1)             AS pct_em_fase_2025_regua_oficial,
       round(100 * avg(CASE WHEN a25.nivel_defasagem_harmonizado = 'Em fase' THEN 1.0 ELSE 0.0 END), 1) AS pct_em_fase_2025_regua_anterior,
       round(avg(a25.defasagem - a24.defasagem), 2)                                                    AS variacao_media_defasagem_oficial,
       round(avg(a25.defasagem_harmonizada - a24.defasagem_harmonizada), 2)                            AS variacao_media_defasagem_harmonizada
FROM passos_gold.fato_aluno_ano a24
JOIN passos_gold.fato_aluno_ano a25 ON a25.id_aluno = a24.id_aluno AND a25.ano = 2025
WHERE a24.ano = 2024;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura.** Os mesmos 753 alunos tinham 53,9% em fase em 2024. Em 2025 seriam 38,8% pela régua nova e 67,2% pela régua anterior. **A queda de 2025 é efeito da mudança de método, não dos alunos.** A estrutura nova tem uma fase por ano escolar. Na anterior, uma fase cobria dois anos escolares, e um aluno até um ano atrás ainda contava como "em fase".
-- MAGIC
-- MAGIC *Limite:* a régua harmonizada é uma estimativa nossa, construída com a tabela oficial de correspondência de fases. Ela serve para comparar anos, não para substituir o IAN oficial de 2025.

-- COMMAND ----------

-- 1c. Os mesmos alunos recuperam atraso de um ano para o outro? Variação média da defasagem harmonizada
SELECT concat(CAST(o.ano AS STRING), ' → ', CAST(d.ano AS STRING))           AS transicao,
       count(*)                                                              AS alunos,
       round(100 * avg(CASE WHEN o.nivel_defasagem_harmonizado = 'Em fase' THEN 1.0 ELSE 0.0 END), 1) AS pct_em_fase_origem,
       round(100 * avg(CASE WHEN d.nivel_defasagem_harmonizado = 'Em fase' THEN 1.0 ELSE 0.0 END), 1) AS pct_em_fase_destino,
       round(avg(d.defasagem_harmonizada - o.defasagem_harmonizada), 2)      AS variacao_media_defasagem
FROM passos_gold.fato_aluno_ano o
JOIN passos_gold.fato_aluno_ano d ON d.id_aluno = o.id_aluno AND d.ano = o.ano + 1
WHERE o.avaliado AND d.avaliado
GROUP BY o.ano, d.ano
ORDER BY o.ano;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura.** Nas três transições, os mesmos alunos recuperam atraso em relação à idade: +0,12 fase (2022 → 2023), +0,27 (2023 → 2024) e +0,33 (2024 → 2025). É a evidência mais consistente de evolução em toda a base, porque acompanha as mesmas pessoas e usa uma única régua.

-- COMMAND ----------

-- 1d. Defasagem por fase (escala harmonizada, alunos avaliados): % em fase em cada ano
SELECT fase_harmonizada,
       fase_harmonizada_nome,
       round(100 * avg(CASE WHEN ano = 2022 AND nivel_defasagem_harmonizado = 'Em fase' THEN 1.0 WHEN ano = 2022 THEN 0.0 END), 0) AS pct_em_fase_2022,
       round(100 * avg(CASE WHEN ano = 2023 AND nivel_defasagem_harmonizado = 'Em fase' THEN 1.0 WHEN ano = 2023 THEN 0.0 END), 0) AS pct_em_fase_2023,
       round(100 * avg(CASE WHEN ano = 2024 AND nivel_defasagem_harmonizado = 'Em fase' THEN 1.0 WHEN ano = 2024 THEN 0.0 END), 0) AS pct_em_fase_2024,
       round(100 * avg(CASE WHEN ano = 2025 AND nivel_defasagem_harmonizado = 'Em fase' THEN 1.0 WHEN ano = 2025 THEN 0.0 END), 0) AS pct_em_fase_2025,
       count_if(ano = 2025)                                                  AS alunos_2025
FROM passos_gold.fato_aluno_ano
WHERE avaliado
GROUP BY fase_harmonizada, fase_harmonizada_nome
ORDER BY fase_harmonizada;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura.** A melhora aparece em quase todas as fases. Em 2025, a defasagem se concentra nas fases de entrada: 35% em fase no Alfa e 51% na Fase 1, contra 73% a 91% nas Fases 2 a 5. Quem chega ao programa já chega atrasado, e o atraso diminui com a permanência.

-- COMMAND ----------

-- 1e. Grupos prioritários: % em fase (régua harmonizada, alunos avaliados) por tipo de escola, gênero e novato x veterano
SELECT 'Tipo de escola' AS recorte, tipo_instituicao AS grupo,
       count(*) AS alunos_ano,
       round(100 * avg(CASE WHEN nivel_defasagem_harmonizado = 'Em fase' THEN 1.0 ELSE 0.0 END), 1) AS pct_em_fase,
       round(100 * avg(CASE WHEN defasagem_harmonizada <= -2 THEN 1.0 ELSE 0.0 END), 1)             AS pct_defasagem_2_fases_ou_mais
FROM passos_gold.fato_aluno_ano WHERE avaliado AND tipo_instituicao IN ('Pública', 'Privada com bolsa ou parceria', 'Privada')
GROUP BY tipo_instituicao
UNION ALL
SELECT 'Gênero', genero, count(*),
       round(100 * avg(CASE WHEN nivel_defasagem_harmonizado = 'Em fase' THEN 1.0 ELSE 0.0 END), 1),
       round(100 * avg(CASE WHEN defasagem_harmonizada <= -2 THEN 1.0 ELSE 0.0 END), 1)
FROM passos_gold.fato_aluno_ano WHERE avaliado
GROUP BY genero
UNION ALL
SELECT 'Tempo de casa', CASE WHEN ingressante_no_ano THEN 'Novato no ano' ELSE 'Veterano' END, count(*),
       round(100 * avg(CASE WHEN nivel_defasagem_harmonizado = 'Em fase' THEN 1.0 ELSE 0.0 END), 1),
       round(100 * avg(CASE WHEN defasagem_harmonizada <= -2 THEN 1.0 ELSE 0.0 END), 1)
FROM passos_gold.fato_aluno_ano WHERE avaliado
GROUP BY CASE WHEN ingressante_no_ano THEN 'Novato no ano' ELSE 'Veterano' END
ORDER BY recorte, grupo;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura — grupos prioritários.**
-- MAGIC
-- MAGIC * **Escola pública:** 44,0% em fase, contra 77,1% dos alunos de escola privada com bolsa ou parceria. São 13,0% com atraso de duas fases ou mais, contra 5,0%. É a maior diferença entre grupos.
-- MAGIC * **Meninos:** 45,6% em fase, contra 49,9% das meninas, e mais atraso de duas fases ou mais (13,8% contra 10,7%).
-- MAGIC * **Novatos:** 45,1% em fase, contra 49,5% dos veteranos.

-- COMMAND ----------

-- 1f. Onde estão os alunos com defasagem severa em 2025 (régua oficial de 2025)
SELECT fase                                                                   AS fase_2025,
       count(*)                                                               AS alunos,
       count_if(nivel_defasagem = 'Severa')                                   AS defasagem_severa,
       round(100 * avg(CASE WHEN nivel_defasagem = 'Severa' THEN 1.0 ELSE 0.0 END), 1) AS pct_severa,
       round(avg(CASE WHEN nivel_defasagem = 'Severa' THEN inde END), 2)      AS inde_medio_dos_severos,
       round(avg(inde), 2)                                                    AS inde_medio_da_fase
FROM passos_gold.fato_aluno_ano
WHERE ano = 2025
GROUP BY fase
ORDER BY fase;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura.** Pela régua oficial de 2025, são 74 alunos em defasagem severa. A Fase 5 (7º ano) concentra 20 deles: quase 1 em cada 5 alunos da fase. Esses alunos também têm INDE bem abaixo da média da fase (por exemplo, 6,41 contra 7,00 na Fase 5 e 5,17 contra 7,09 na Fase 2). **Recomendação:** tratar os 74 como lista nominal de acompanhamento, começando pela Fase 5.

-- COMMAND ----------

-- MAGIC %md
-- MAGIC ## 2. Desempenho acadêmico (IDA)
-- MAGIC *O desempenho está melhorando, estagnado ou caindo? Onde estão as mudanças mais relevantes? Como separar tendência de oscilação?*

-- COMMAND ----------

-- 2a. IDA e notas por ano (todos os avaliados): a fotografia de cada ano
SELECT ano,
       count_if(avaliado)               AS alunos_avaliados,
       round(avg(ida), 2)               AS ida_medio,
       round(median(ida), 2)            AS ida_mediano,
       round(avg(nota_matematica), 2)   AS matematica,
       round(avg(nota_portugues), 2)    AS portugues,
       round(avg(nota_ingles), 2)       AS ingles,
       round(100 * avg(CASE WHEN ida < 5 THEN 1.0 WHEN ida IS NOT NULL THEN 0.0 END), 1) AS pct_ida_abaixo_de_5
FROM passos_gold.fato_aluno_ano
GROUP BY ano
ORDER BY ano;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura.** A fotografia de cada ano mostra o IDA subindo de 6,09 para 6,67 e depois caindo para 6,35 e 5,98. A parcela com IDA abaixo de 5 foi de 27,3% (2022) a 14,5% (2023) e voltou a 27,9% (2025). Em 2025, Matemática é a nota mais baixa (5,67). Mas a fotografia mistura alunos diferentes a cada ano. A consulta seguinte acompanha os mesmos alunos.

-- COMMAND ----------

-- 2b. Mesmos alunos: variação do IDA de um ano para o outro, com margem de erro (intervalo de 95%)
SELECT transicao,
       count(*)                                                        AS alunos,
       round(avg(ida_origem), 2)                                       AS ida_origem,
       round(avg(ida_destino), 2)                                      AS ida_destino,
       round(avg(variacao_ida), 2)                                     AS variacao_media_ida,
       round(1.96 * stddev(variacao_ida) / sqrt(count(*)), 2)          AS margem_de_erro,
       CASE WHEN abs(avg(variacao_ida)) > 1.96 * stddev(variacao_ida) / sqrt(count(*)) THEN 'Mudança real (fora da margem)' ELSE 'Dentro da margem de erro' END AS leitura,
       round(100 * avg(CASE WHEN variacao_ida <= -1 THEN 1.0 ELSE 0.0 END), 1) AS pct_caiu_1_ponto_ou_mais,
       round(100 * avg(CASE WHEN variacao_ida >= 1 THEN 1.0 ELSE 0.0 END), 1)  AS pct_subiu_1_ponto_ou_mais
FROM passos_gold.fato_transicao_anual
GROUP BY transicao
ORDER BY transicao;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura — resposta à pergunta.** Entre os alunos que permanecem, o IDA **não está melhorando**:
-- MAGIC
-- MAGIC * 2022 → 2023: +0,11, dentro da margem de erro (±0,13). Não dá para afirmar que mudou.
-- MAGIC * 2023 → 2024: -0,48, fora da margem.
-- MAGIC * 2024 → 2025: -0,56, fora da margem. 42,9% dos alunos perderam 1 ponto ou mais e 18,6% ganharam.
-- MAGIC
-- MAGIC São duas quedas seguidas, e as duas superam a margem de erro.

-- COMMAND ----------

-- 2c. A mudança aparece em todas as fases ou só em algumas? Variação do IDA por fase de origem e transição
SELECT fase_harmonizada_origem,
       fase_harmonizada_nome_origem,
       round(avg(CASE WHEN ano_origem = 2022 THEN variacao_ida END), 2) AS var_ida_2022_2023,
       round(avg(CASE WHEN ano_origem = 2023 THEN variacao_ida END), 2) AS var_ida_2023_2024,
       round(avg(CASE WHEN ano_origem = 2024 THEN variacao_ida END), 2) AS var_ida_2024_2025,
       count_if(ano_origem = 2024)                                      AS alunos_2024_2025
FROM passos_gold.fato_transicao_anual
GROUP BY fase_harmonizada_origem, fase_harmonizada_nome_origem
ORDER BY fase_harmonizada_origem;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura.** A queda não é uniforme. Em 2024 → 2025 ela se concentra nas fases iniciais: Alfa (-1,17), Fase 1 (-1,46) e Fase 2 (-0,71). As Fases 3 e 4 subiram (+0,24 e +0,43). Em 2023 → 2024 a maior queda foi na Fase 2 (-1,38). As fases iniciais são justamente as que foram desdobradas na reestruturação de 2025.

-- COMMAND ----------

-- 2d. IDA por etapa de ensino e ano (todos os avaliados)
SELECT etapa_ensino,
       round(avg(CASE WHEN ano = 2022 THEN ida END), 2) AS ida_2022,
       round(avg(CASE WHEN ano = 2023 THEN ida END), 2) AS ida_2023,
       round(avg(CASE WHEN ano = 2024 THEN ida END), 2) AS ida_2024,
       round(avg(CASE WHEN ano = 2025 THEN ida END), 2) AS ida_2025
FROM passos_gold.fato_aluno_ano
WHERE avaliado AND publico_escolar
GROUP BY etapa_ensino
ORDER BY etapa_ensino;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura.** Por etapa, só o ensino médio (Fases 5 a 7) tem alta em todos os anos: 5,89 → 6,36 → 6,43 → 6,67. As Fases 3 e 4 estão no patamar mais baixo e estável (5,45 em 2022 e em 2025). As fases iniciais caíram de 6,80 para 5,84 no último ano.

-- COMMAND ----------

-- 2e. Quem avançou de fase teve queda maior? (a prova da fase seguinte é mais difícil)
SELECT transicao,
       CASE WHEN fases_avancadas <= 0 THEN '1. Ficou na mesma fase' WHEN fases_avancadas = 1 THEN '2. Avançou 1 fase' ELSE '3. Avançou 2 fases ou mais' END AS avanco,
       count(*)                          AS alunos,
       round(avg(variacao_ida), 2)       AS variacao_media_ida,
       round(avg(variacao_ieg), 2)       AS variacao_media_ieg
FROM passos_gold.fato_transicao_anual
GROUP BY transicao, CASE WHEN fases_avancadas <= 0 THEN '1. Ficou na mesma fase' WHEN fases_avancadas = 1 THEN '2. Avançou 1 fase' ELSE '3. Avançou 2 fases ou mais' END
ORDER BY transicao, avanco;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura — o limite do IDA.** Quem ficou na mesma fase ganhou nota (+0,84 e +0,26) ou perdeu pouco (-0,20). Quem avançou uma fase perdeu nota nas três transições (-0,25, -0,71 e -0,67). A prova fica mais difícil a cada fase, então parte da "queda" é o aluno sendo medido por uma régua mais exigente. **O IDA compara alunos dentro da mesma fase; não mede aprendizado acumulado entre fases.**
-- MAGIC
-- MAGIC **Como separar tendência de oscilação.** Usamos cinco testes. Uma mudança só é tratada como tendência quando passa em todos:
-- MAGIC
-- MAGIC | Teste | Queda do IDA 2023 → 2024 | Queda do IDA 2024 → 2025 |
-- MAGIC |---|---|---|
-- MAGIC | 1. Vale para os mesmos alunos? | Sim | Sim |
-- MAGIC | 2. Supera a margem de erro? | Sim | Sim |
-- MAGIC | 3. Repete-se em dois ciclos? | Sim | Sim |
-- MAGIC | 4. É generalizada entre as fases? | Não: cai em 4 de 7 fases | Não: cai em 5 de 8 fases |
-- MAGIC | 5. Não coincide com mudança de instrumento? | Sim | **Não** (reestruturação das fases) |
-- MAGIC
-- MAGIC Conclusão: a queda é real nas fases iniciais (Alfa, 1 e 2), não no programa todo, e merece ação ali. A leitura de 2025 precisa de cautela, porque coincide com a mudança de fases.

-- COMMAND ----------

-- MAGIC %md
-- MAGIC ## 3. Engajamento (IEG)
-- MAGIC *Como o engajamento se relaciona com o desempenho (IDA) e com o ponto de virada (IPV)? Há padrões de engajamento associados a resultados melhores?*

-- COMMAND ----------

-- 3a. Correlação do IEG com IDA e IPV em cada ano (1 = andam juntos, 0 = sem relação)
SELECT ano,
       count_if(avaliado)           AS alunos,
       round(avg(ieg), 2)           AS ieg_medio,
       round(corr(ieg, ida), 2)     AS correlacao_ieg_ida,
       round(corr(ieg, ipv), 2)     AS correlacao_ieg_ipv
FROM passos_gold.fato_aluno_ano
WHERE avaliado
GROUP BY ano
ORDER BY ano;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura.** Engajamento e desempenho andam juntos em todos os anos: a correlação entre IEG e IDA fica entre 0,46 e 0,61, e entre IEG e IPV, entre 0,45 e 0,59.

-- COMMAND ----------

-- 3b. Resultados por faixa de engajamento (todos os anos)
SELECT faixa_ieg,
       count(*)                                                                         AS alunos_ano,
       round(avg(ida), 2)                                                               AS ida_medio,
       round(avg(ipv), 2)                                                               AS ipv_medio,
       round(avg(inde), 2)                                                              AS inde_medio,
       round(100 * avg(CASE WHEN pedra = 'Quartzo' THEN 1.0 ELSE 0.0 END), 1)           AS pct_quartzo,
       round(100 * avg(CASE WHEN pedra = 'Topázio' THEN 1.0 ELSE 0.0 END), 1)           AS pct_topazio,
       round(100 * avg(CASE WHEN presente_no_ano_seguinte IS NOT NULL AND fase_harmonizada <= 6
                            THEN CASE WHEN presente_no_ano_seguinte THEN 1.0 ELSE 0.0 END END), 1) AS pct_permaneceu_no_ano_seguinte
FROM passos_gold.fato_aluno_ano
WHERE avaliado
GROUP BY faixa_ieg
ORDER BY faixa_ieg;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura.** O padrão é uma escada. Da faixa mais baixa de engajamento para a mais alta:
-- MAGIC
-- MAGIC * o IDA médio sobe de 4,45 para 7,14 e o IPV, de 6,35 para 8,11;
-- MAGIC * a parcela em Quartzo cai de 49,2% para 0,6% e a de Topázio sobe de 0% para 49,4%;
-- MAGIC * a permanência no ano seguinte sobe de 45,4% para 85,2%.
-- MAGIC
-- MAGIC *Limite:* o IEG entra no INDE com peso de 20%, então parte da relação com a Pedra é mecânica. IDA e IPV são medidos à parte, mas o IPV é dado por um conselho que conhece o engajamento do aluno.

-- COMMAND ----------

-- 3c. O engajamento de um ano antecipa o resultado do ano seguinte? (mesmos alunos)
SELECT CASE WHEN ieg_origem < 7 THEN '1. Abaixo de 7' WHEN ieg_origem < 8 THEN '2. De 7 a 8' WHEN ieg_origem < 9 THEN '3. De 8 a 9' ELSE '4. De 9 a 10' END AS faixa_ieg_no_ano_de_origem,
       count(*)                                                                    AS alunos,
       round(avg(ida_destino), 2)                                                  AS ida_no_ano_seguinte,
       round(avg(ipv_destino), 2)                                                  AS ipv_no_ano_seguinte,
       round(100 * avg(CASE WHEN pedra_destino = 'Quartzo' THEN 1.0 ELSE 0.0 END), 1) AS pct_quartzo_no_ano_seguinte,
       round(100 * avg(CASE WHEN pedra_destino = 'Topázio' THEN 1.0 ELSE 0.0 END), 1) AS pct_topazio_no_ano_seguinte
FROM passos_gold.fato_transicao_anual
GROUP BY CASE WHEN ieg_origem < 7 THEN '1. Abaixo de 7' WHEN ieg_origem < 8 THEN '2. De 7 a 8' WHEN ieg_origem < 9 THEN '3. De 8 a 9' ELSE '4. De 9 a 10' END
ORDER BY faixa_ieg_no_ano_de_origem;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura.** O engajamento de um ano antecipa o resultado do seguinte. Dos alunos com IEG abaixo de 7, 33,8% estavam em Quartzo no ano seguinte e 4,0% em Topázio. Dos que tinham IEG de 9 a 10, 3,6% estavam em Quartzo e 47,3% em Topázio.

-- COMMAND ----------

-- 3d. Quando o engajamento do aluno muda, o desempenho muda junto?
SELECT CASE WHEN variacao_ieg <= -1 THEN '1. IEG caiu 1 ponto ou mais' WHEN variacao_ieg < 1 THEN '2. IEG estável' ELSE '3. IEG subiu 1 ponto ou mais' END AS mudanca_no_engajamento,
       count(*)                          AS alunos,
       round(avg(variacao_ida), 2)       AS variacao_media_ida,
       round(avg(variacao_ipv), 2)       AS variacao_media_ipv,
       round(avg(variacao_inde), 2)      AS variacao_media_inde
FROM passos_gold.fato_transicao_anual
GROUP BY CASE WHEN variacao_ieg <= -1 THEN '1. IEG caiu 1 ponto ou mais' WHEN variacao_ieg < 1 THEN '2. IEG estável' ELSE '3. IEG subiu 1 ponto ou mais' END
ORDER BY mudanca_no_engajamento;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura.** Quando o engajamento do aluno cai 1 ponto ou mais, o IDA cai em média 1,27 e o IPV, 0,96. Quando sobe 1 ponto ou mais, o IDA sobe 0,44 e o IPV, 0,35. A relação aparece no nível e na variação, o que a torna o sinal mais útil para acompanhamento. Associação não prova causa: um aluno pode se desengajar por causa de notas ruins, e não o contrário.

-- COMMAND ----------

-- MAGIC %md
-- MAGIC ## 4. Autoavaliação (IAA)
-- MAGIC *A percepção dos alunos sobre si mesmos é coerente com o desempenho e o engajamento? Que diferenças merecem investigação?*

-- COMMAND ----------

-- 4a. Autoavaliação por ano, só de quem respondeu, e relação com desempenho e engajamento
SELECT ano,
       count_if(autoavaliacao_respondida)                                         AS responderam,
       count_if(NOT autoavaliacao_respondida)                                     AS nao_responderam,
       round(avg(iaa), 2)                                                         AS iaa_medio,
       round(100 * avg(CASE WHEN iaa >= 9 THEN 1.0 WHEN iaa IS NOT NULL THEN 0.0 END), 1) AS pct_iaa_9_ou_mais,
       round(corr(iaa, ida), 2)                                                   AS correlacao_iaa_ida,
       round(corr(iaa, ieg), 2)                                                   AS correlacao_iaa_ieg
FROM passos_gold.fato_aluno_ano
WHERE avaliado
GROUP BY ano
ORDER BY ano;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura.** A autoavaliação é alta e quase não muda: média de 8,6 a 8,7 em todos os anos, com cerca de metade dos alunos com nota 9 ou mais. A correlação com o desempenho (0,11 a 0,15) e com o engajamento (0,12 a 0,19) é fraca. **A percepção dos alunos não acompanha o resultado.**

-- COMMAND ----------

-- 4b. A autoavaliação acompanha a nota? IAA médio por faixa de desempenho
SELECT CASE WHEN ida < 4 THEN '1. IDA abaixo de 4' WHEN ida < 6 THEN '2. IDA de 4 a 6' WHEN ida < 8 THEN '3. IDA de 6 a 8' ELSE '4. IDA de 8 a 10' END AS faixa_de_desempenho,
       count(*)                 AS alunos_ano,
       round(avg(ida), 2)       AS ida_medio,
       round(avg(iaa), 2)       AS iaa_medio,
       round(avg(iaa - ida), 2) AS diferenca_media_iaa_menos_ida
FROM passos_gold.fato_aluno_ano
WHERE avaliado AND autoavaliacao_respondida
GROUP BY CASE WHEN ida < 4 THEN '1. IDA abaixo de 4' WHEN ida < 6 THEN '2. IDA de 4 a 6' WHEN ida < 8 THEN '3. IDA de 6 a 8' ELSE '4. IDA de 8 a 10' END
ORDER BY faixa_de_desempenho;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura.** Alunos com IDA abaixo de 4 se avaliam com 8,53, e alunos com IDA de 8 a 10, com 8,93. A nota muda 5,9 pontos entre os grupos e a autoavaliação, 0,4. A distância entre percepção e desempenho vai de 5,71 pontos no grupo de menor nota a 0,26 no de maior.

-- COMMAND ----------

-- 4c. Perfis de percepção x desempenho
SELECT perfil_autoavaliacao,
       count(*)                                                AS alunos_ano,
       round(100 * count(*) / sum(count(*)) OVER (), 1)        AS pct,
       round(avg(iaa), 2)                                      AS iaa_medio,
       round(avg(ida), 2)                                      AS ida_medio,
       round(avg(ieg), 2)                                      AS ieg_medio,
       round(avg(inde), 2)                                     AS inde_medio
FROM passos_gold.fato_aluno_ano
WHERE avaliado
GROUP BY perfil_autoavaliacao
ORDER BY alunos_ano DESC;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura — diferenças que merecem investigação.**
-- MAGIC
-- MAGIC * **Percepção muito acima do desempenho (33,8%):** IAA de 9,00 com IDA de 4,43 e o menor engajamento (7,67). O aluno não percebe a própria dificuldade, ou o questionário mede bem-estar e não percepção de aprendizado.
-- MAGIC * **Percepção abaixo do desempenho (2,9%, 112 casos):** IDA de 8,66 e engajamento alto com IAA de 6,95. São bons alunos que não se sentem bem, o que vale uma conversa com a psicologia.
-- MAGIC * **Não responderam (6,5%):** têm o INDE mais baixo (6,16), em parte pelo motivo mostrado na consulta seguinte.

-- COMMAND ----------

-- 4d. Quanto custa não responder a autoavaliação? Alunos de 2023 que não responderam:
--     Pedra oficial x Pedra que teriam se o IAA fosse a média de quem respondeu
WITH media AS (
  SELECT avg(iaa) AS iaa_medio_2023 FROM passos_gold.fato_aluno_ano WHERE ano = 2023 AND autoavaliacao_respondida
),
simulado AS (
  SELECT f.pedra AS pedra_oficial,
         f.inde,
         f.inde + 0.1 * m.iaa_medio_2023 AS inde_simulado
  FROM passos_gold.fato_aluno_ano f CROSS JOIN media m
  WHERE f.ano = 2023 AND f.avaliado AND NOT f.autoavaliacao_respondida
)
SELECT count(*)                                                       AS alunos_que_nao_responderam,
       round(avg(inde), 2)                                            AS inde_oficial_medio,
       round(avg(inde_simulado), 2)                                   AS inde_simulado_medio,
       count_if(pedra_oficial = 'Quartzo')                            AS quartzo_oficial,
       count_if(inde_simulado < 6)                                    AS quartzo_simulado,
       count_if(pedra_oficial = 'Topázio')                            AS topazio_oficial,
       count_if(inde_simulado >= 8)                                   AS topazio_simulado,
       count_if(pedra_oficial <> CASE WHEN inde_simulado < 6 THEN 'Quartzo' WHEN inde_simulado < 7 THEN 'Ágata' WHEN inde_simulado < 8 THEN 'Ametista' ELSE 'Topázio' END) AS mudariam_de_pedra
FROM simulado;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura.** Em 2023, 186 alunos avaliados não responderam a autoavaliação, e o INDE contou zero. Isso tira em média 0,86 ponto do INDE de cada um. Com o IAA médio de quem respondeu, o grupo teria 11 alunos em Quartzo em vez de 51 e 39 em Topázio em vez de 1. **155 dos 186 mudariam de Pedra.**
-- MAGIC
-- MAGIC **Recomendação:** tratar questionário não respondido como dado ausente (recalcular o INDE com os pesos dos demais indicadores) ou cobrar a resposta antes do fechamento. Custo baixo, efeito direto na classificação.

-- COMMAND ----------

-- MAGIC %md
-- MAGIC ## 5. Aspectos psicossociais (IPS)
-- MAGIC *Há padrões psicossociais associados a mudanças no desempenho ou no engajamento? O que merece atenção, dados os limites da base?*

-- COMMAND ----------

-- 5a. IPS por ano: 2023 destoa dos demais (sinal de mudança de instrumento, não de mudança dos alunos)
SELECT ano,
       count(ips)                    AS alunos_com_ips,
       round(avg(ips), 2)            AS ips_medio,
       round(median(ips), 2)         AS ips_mediano,
       round(min(ips), 2)            AS ips_minimo,
       round(max(ips), 2)            AS ips_maximo,
       count(DISTINCT round(ips, 2)) AS valores_distintos
FROM passos_gold.fato_aluno_ano
WHERE avaliado
GROUP BY ano
ORDER BY ano;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura.** O IPS de 2023 destoa: média de 5,13 e mediana de 5,0, contra médias de 6,8 a 6,9 e mediana de 7,5 nos outros três anos. Uma diferença desse tamanho, só em um ano e com retorno ao patamar anterior, indica mudança de instrumento ou de critério. **Comparar o IPS de 2023 com o de outros anos em valor absoluto leva a conclusões erradas.**

-- COMMAND ----------

-- 5b. Nível: alunos com IPS mais baixo têm resultados piores? (2022, 2024 e 2025; 2023 fica fora pela mudança de escala)
SELECT CASE WHEN ips <= 5 THEN '1. IPS até 5' WHEN ips <= 6.5 THEN '2. IPS de 5 a 6,5' WHEN ips <= 7.5 THEN '3. IPS de 6,5 a 7,5' ELSE '4. IPS acima de 7,5' END AS faixa_ips,
       count(*)                                                                AS alunos_ano,
       round(avg(ida), 2)                                                      AS ida_medio,
       round(avg(ieg), 2)                                                      AS ieg_medio,
       round(avg(ipv), 2)                                                      AS ipv_medio,
       round(100 * avg(CASE WHEN pedra = 'Quartzo' THEN 1.0 ELSE 0.0 END), 1)  AS pct_quartzo
FROM passos_gold.fato_aluno_ano
WHERE avaliado AND ano <> 2023
GROUP BY CASE WHEN ips <= 5 THEN '1. IPS até 5' WHEN ips <= 6.5 THEN '2. IPS de 5 a 6,5' WHEN ips <= 7.5 THEN '3. IPS de 6,5 a 7,5' ELSE '4. IPS acima de 7,5' END
ORDER BY faixa_ips;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura.** No nível, o IPS separa grupos: 30,2% dos alunos com IPS até 5 estão em Quartzo, contra 4,9% dos que têm IPS acima de 7,5. O IDA vai de 5,60 a 6,47 entre as faixas. *Limite:* o IPS entra no INDE com peso de 10%, o que explica parte da relação com a Pedra.

-- COMMAND ----------

-- 5c. Mudança: o IPS de um ano antecipa a variação de desempenho ou de engajamento no ano seguinte?
SELECT transicao,
       count(*)                                    AS alunos,
       round(corr(ips_origem, variacao_ida), 2)    AS corr_ips_origem_x_variacao_ida,
       round(corr(ips_origem, variacao_ieg), 2)    AS corr_ips_origem_x_variacao_ieg,
       round(corr(variacao_ips, variacao_ida), 2)  AS corr_variacao_ips_x_variacao_ida,
       round(corr(variacao_ips, variacao_ieg), 2)  AS corr_variacao_ips_x_variacao_ieg
FROM passos_gold.fato_transicao_anual
GROUP BY transicao
ORDER BY transicao;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura — resposta à pergunta.** O IPS **não antecipa mudanças**. A correlação entre o IPS de um ano e a variação de IDA ou de IEG no ano seguinte fica entre -0,08 e 0,06, praticamente zero. A variação do próprio IPS também não acompanha a variação de desempenho (0,00 a 0,08) e acompanha pouco a de engajamento (até 0,14).

-- COMMAND ----------

-- 5d. Recomendação da psicologia em 2022 e o que aconteceu com o aluno em 2023
SELECT a.recomendacao_psicologia,
       count(*)                                                                            AS alunos_2022,
       round(avg(a.ips), 2)                                                                AS ips_medio,
       round(avg(a.inde), 2)                                                               AS inde_medio_2022,
       round(100 * avg(CASE WHEN a.presente_no_ano_seguinte THEN 1.0 ELSE 0.0 END), 1)     AS pct_permaneceu_em_2023,
       round(avg(t.variacao_ida), 2)                                                       AS variacao_ida_de_quem_ficou,
       round(avg(t.variacao_ieg), 2)                                                       AS variacao_ieg_de_quem_ficou
FROM passos_gold.fato_aluno_ano a
LEFT JOIN passos_gold.fato_transicao_anual t ON t.id_aluno = a.id_aluno AND t.ano_origem = 2022
WHERE a.ano = 2022
GROUP BY a.recomendacao_psicologia
ORDER BY alunos_2022 DESC;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura.** Os alunos que a psicologia marcou como "Requer avaliação" em 2022 (158) tinham INDE mais baixo (6,71 contra 7,22 dos "Sem limitações"), mas permaneceram na mesma proporção (72,2% contra 73,6%) e evoluíram de forma parecida. O grupo "Não indicado" (37 alunos) é o que mais preocupa: menor INDE (6,29), menor permanência (64,9%) e queda de IDA (-0,48).
-- MAGIC
-- MAGIC **O que merece atenção da equipe pedagógica**
-- MAGIC
-- MAGIC 1. Alunos com IPS até 5: três em cada dez estão em Quartzo.
-- MAGIC 2. Bons alunos que se avaliam mal (pergunta 4): sinal psicossocial que o IPS não captura.
-- MAGIC 3. Registrar a recomendação da psicologia todos os anos. Ela só existe em 2022, e por isso não é possível medir o efeito do atendimento.
-- MAGIC
-- MAGIC *Limites:* escala com poucos valores possíveis, quebra de série em 2023 e ausência de dados sobre o atendimento prestado.

-- COMMAND ----------

-- MAGIC %md
-- MAGIC ## 6. Aspectos psicopedagógicos (IPP)
-- MAGIC *As avaliações psicopedagógicas reforçam ou divergem da defasagem medida pelo IAN? Que situações pedem análise mais profunda?*

-- COMMAND ----------

-- 6a. IPP médio por nível de defasagem (2023 a 2025, anos em que o IPP existe)
SELECT ano,
       nivel_defasagem,
       count(*)              AS alunos,
       round(avg(ipp), 2)    AS ipp_medio,
       round(median(ipp), 2) AS ipp_mediano
FROM passos_gold.fato_aluno_ano
WHERE avaliado AND ipp IS NOT NULL
GROUP BY ano, nivel_defasagem
ORDER BY ano, CASE nivel_defasagem WHEN 'Em fase' THEN 1 WHEN 'Moderada' THEN 2 ELSE 3 END;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura.** O IPP acompanha a defasagem na direção esperada, mas com pouca força: alunos em fase têm IPP médio de 7,7 a 8,0, e alunos em defasagem severa, de 6,8 a 7,3. A diferença entre os extremos é de cerca de 1 ponto.

-- COMMAND ----------

-- 6b. Cruzamento: faixa de IPP x nível de defasagem (régua harmonizada, 2023 a 2025)
SELECT CASE WHEN ipp <= 6.25 THEN '1. IPP até 6,25' WHEN ipp <= 7.5 THEN '2. IPP de 6,25 a 7,5' WHEN ipp <= 8.75 THEN '3. IPP de 7,5 a 8,75' ELSE '4. IPP acima de 8,75' END AS faixa_ipp,
       count(*)                                                                                       AS alunos_ano,
       round(100 * avg(CASE WHEN nivel_defasagem_harmonizado = 'Em fase' THEN 1.0 ELSE 0.0 END), 1)   AS pct_em_fase,
       round(100 * avg(CASE WHEN defasagem_harmonizada = -1 THEN 1.0 ELSE 0.0 END), 1)                AS pct_1_fase_atras,
       round(100 * avg(CASE WHEN defasagem_harmonizada <= -2 THEN 1.0 ELSE 0.0 END), 1)               AS pct_2_fases_ou_mais_atras,
       round(corr(ipp, defasagem_harmonizada), 2)                                                     AS correlacao_dentro_da_faixa
FROM passos_gold.fato_aluno_ano
WHERE avaliado AND ipp IS NOT NULL
GROUP BY CASE WHEN ipp <= 6.25 THEN '1. IPP até 6,25' WHEN ipp <= 7.5 THEN '2. IPP de 6,25 a 7,5' WHEN ipp <= 8.75 THEN '3. IPP de 7,5 a 8,75' ELSE '4. IPP acima de 8,75' END
ORDER BY faixa_ipp;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura.** Entre os alunos com IPP até 6,25, 39,2% estão em fase e 20,3% têm atraso de duas fases ou mais. Entre os de IPP acima de 8,75, 68,3% estão em fase e 1,9% têm esse atraso. **O IPP reforça o IAN, mas não o repete:** a correlação entre os dois é de 0,18 a 0,28. Eles medem coisas diferentes. O IAN compara fase e idade; o IPP é a avaliação de quem acompanha o aluno em sala.

-- COMMAND ----------

-- 6c. Casos em que IPP e defasagem contam histórias diferentes (régua harmonizada)
SELECT ano,
       count(*)                                                                          AS alunos_com_ipp,
       round(corr(ipp, defasagem_harmonizada), 2)                                        AS correlacao_ipp_defasagem,
       count_if(nivel_defasagem_harmonizado = 'Em fase' AND ipp <= 6.25)                 AS em_fase_com_ipp_baixo,
       count_if(defasagem_harmonizada <= -2 AND ipp > 8)                                 AS atraso_de_2_fases_com_ipp_alto,
       count_if(defasagem_harmonizada <= -1 AND ipp > 8.75)                              AS defasado_com_ipp_muito_alto
FROM passos_gold.fato_aluno_ano
WHERE avaliado AND ipp IS NOT NULL
GROUP BY ano
ORDER BY ano;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura.** Em cada ano há dezenas de alunos em que os dois indicadores contam histórias opostas. Em 2025: 43 alunos em fase com IPP baixo e 36 defasados com IPP muito alto.

-- COMMAND ----------

-- 6d. Os dois grupos divergentes em 2025: como estão nos outros indicadores
SELECT CASE
         WHEN nivel_defasagem_harmonizado = 'Em fase' AND ipp <= 6.25 THEN 'Em fase, mas IPP baixo (até 6,25)'
         WHEN defasagem_harmonizada <= -1 AND ipp > 8.75 THEN 'Defasado, mas IPP muito alto (acima de 8,75)'
         ELSE 'Demais alunos'
       END                           AS grupo,
       count(*)                      AS alunos,
       round(avg(ida), 2)            AS ida_medio,
       round(avg(ieg), 2)            AS ieg_medio,
       round(avg(ipv), 2)            AS ipv_medio,
       round(avg(inde), 2)           AS inde_medio,
       round(100 * avg(CASE WHEN prioridade_acompanhamento = '1. Alta' THEN 1.0 ELSE 0.0 END), 1) AS pct_prioridade_alta
FROM passos_gold.fato_aluno_ano
WHERE ano = 2025 AND avaliado
GROUP BY 1
ORDER BY alunos;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura — situações que justificam análise mais aprofundada (2025).**
-- MAGIC
-- MAGIC * **Em fase, mas com IPP baixo (43 alunos):** IDA de 4,35, IPV de 5,08 e INDE de 5,89. O IAN diz que está tudo bem, e os demais indicadores dizem o contrário: 65,1% deles estão em prioridade Alta. É um risco que o IAN esconde.
-- MAGIC * **Defasados, mas com IPP muito alto (36 alunos):** IDA de 7,50, IEG de 9,56 e INDE de 8,40. Nenhum está em prioridade Alta. São candidatos a avançar de fase mais rápido.

-- COMMAND ----------

-- MAGIC %md
-- MAGIC ## 7. Ponto de virada (IPV)
-- MAGIC *Quais indicadores têm maior associação com o IPV? Que padrões diferenciam alunos com trajetórias distintas?*

-- COMMAND ----------

-- 7a. Correlação do IPV com cada indicador, por ano
SELECT ano,
       round(corr(ipv, ipp), 2) AS ipv_x_ipp,
       round(corr(ipv, ida), 2) AS ipv_x_ida,
       round(corr(ipv, ieg), 2) AS ipv_x_ieg,
       round(corr(ipv, ips), 2) AS ipv_x_ips,
       round(corr(ipv, iaa), 2) AS ipv_x_iaa,
       round(corr(ipv, ian), 2) AS ipv_x_ian
FROM passos_gold.fato_aluno_ano
WHERE avaliado
GROUP BY ano
ORDER BY ano;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura.** O indicador mais associado ao IPV é o IPP, e a associação cresce a cada ano: 0,52 (2023), 0,75 (2024) e 0,81 (2025). Em seguida vêm IDA (0,51 a 0,66) e IEG (0,45 a 0,59). IAA, IPS e IAN têm associação fraca. Como IPP e IPV são dados pelo mesmo conselho de pedagogos e professores, a alta da correlação sugere que as duas notas estão ficando redundantes.

-- COMMAND ----------

-- MAGIC %python
-- MAGIC # 7a-bis. Peso de cada indicador para explicar o IPV, descontando os demais (regressão linear com variáveis padronizadas)
-- MAGIC import numpy as np
-- MAGIC
-- MAGIC indicadores = ["ipp", "ida", "ieg", "ips", "iaa", "ian"]
-- MAGIC linhas = []
-- MAGIC for ano in (2023, 2024, 2025):
-- MAGIC     dados = (spark.table("workspace.passos_gold.fato_aluno_ano")
-- MAGIC                   .where(f"ano = {ano} AND avaliado")
-- MAGIC                   .select("ipv", *indicadores).dropna().toPandas())
-- MAGIC     z = (dados - dados.mean()) / dados.std()
-- MAGIC     X = np.column_stack([np.ones(len(z))] + [z[c].to_numpy() for c in indicadores])
-- MAGIC     coef, *_ = np.linalg.lstsq(X, z["ipv"].to_numpy(), rcond=None)
-- MAGIC     r2 = 1 - ((z["ipv"].to_numpy() - X @ coef) ** 2).sum() / ((z["ipv"] - z["ipv"].mean()) ** 2).sum()
-- MAGIC     linhas.append((ano, len(z), round(float(r2), 2)) + tuple(round(float(c), 2) for c in coef[1:]))
-- MAGIC display(spark.createDataFrame(linhas, "ano int, alunos int, r2 double, " + ", ".join(f"peso_{c} double" for c in indicadores)))

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura.** Descontando a influência dos demais indicadores, o IPP continua sendo o que mais pesa para explicar o IPV (0,38 em 2023 e cerca de 0,6 em 2024 e 2025), seguido de IDA e IEG (entre 0,16 e 0,29). IPS, IAA e IAN ficam perto de zero. Juntos, os seis indicadores explicam 47% da variação do IPV em 2023, 65% em 2024 e 76% em 2025: a cada ano o IPV traz menos informação nova.

-- COMMAND ----------

-- 7b. Quem atingiu o Ponto de Virada em 2022 (único ano com a marcação)
SELECT CASE WHEN atingiu_ponto_virada THEN 'Atingiu o Ponto de Virada' ELSE 'Não atingiu' END AS grupo,
       count(*)               AS alunos,
       round(min(ipv), 2)     AS ipv_minimo,
       round(avg(ipv), 2)     AS ipv_medio,
       round(avg(ida), 2)     AS ida_medio,
       round(avg(ieg), 2)     AS ieg_medio,
       round(avg(iaa), 2)     AS iaa_medio,
       round(avg(ips), 2)     AS ips_medio,
       round(avg(inde), 2)    AS inde_medio,
       round(100 * avg(CASE WHEN pedra = 'Topázio' THEN 1.0 ELSE 0.0 END), 1) AS pct_topazio,
       round(100 * avg(CASE WHEN presente_no_ano_seguinte THEN 1.0 ELSE 0.0 END), 1) AS pct_permaneceu_em_2023
FROM passos_gold.fato_aluno_ano
WHERE ano = 2022
GROUP BY atingiu_ponto_virada
ORDER BY grupo;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura.** Em 2022, 113 alunos (13,1%) atingiram o Ponto de Virada. Todos têm IPV de 8,375 ou mais, e nenhum aluno abaixo disso atingiu: na prática, o Ponto de Virada de 2022 foi um corte no IPV. Quem atingiu tem IDA de 7,87 (contra 5,82), IEG de 9,01 (contra 7,72), 60,2% em Topázio (contra 8,3%) e permaneceu mais no ano seguinte (87,6% contra 67,1%).

-- COMMAND ----------

-- 7c. Alunos com IPV de 8,375 ou mais (o corte observado em 2022), por ano
SELECT ano,
       count_if(avaliado)                                                                  AS alunos_avaliados,
       count_if(ipv >= 8.375)                                                              AS ipv_no_patamar_do_ponto_de_virada,
       round(100 * avg(CASE WHEN ipv >= 8.375 THEN 1.0 WHEN ipv IS NOT NULL THEN 0.0 END), 1) AS pct
FROM passos_gold.fato_aluno_ano
WHERE avaliado
GROUP BY ano
ORDER BY ano;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura.** Aplicando o corte de 2022 aos outros anos, a parcela de alunos no patamar do Ponto de Virada seria 13,1%, 35,0%, 15,2% e 28,8%. Uma variação desse tamanho de um ano para o outro indica que o critério de atribuição do IPV muda entre os anos. **A marcação de quem atingiu o Ponto de Virada só existe em 2022. Voltar a registrá-la permitiria acompanhar o principal objetivo do programa.**

-- COMMAND ----------

-- 7d. Trajetórias: o que muda junto quando o aluno sobe ou cai de Pedra
SELECT movimento_pedra,
       count(*)                         AS alunos,
       round(avg(ipv_origem), 2)        AS ipv_na_origem,
       round(avg(variacao_ipv), 2)      AS variacao_ipv,
       round(avg(variacao_ida), 2)      AS variacao_ida,
       round(avg(variacao_ieg), 2)      AS variacao_ieg,
       round(avg(variacao_ipp), 2)      AS variacao_ipp,
       round(avg(variacao_ips), 2)      AS variacao_ips
FROM passos_gold.fato_transicao_anual
GROUP BY movimento_pedra
ORDER BY CASE movimento_pedra WHEN 'Subiu' THEN 1 WHEN 'Manteve' THEN 2 ELSE 3 END;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura — trajetórias distintas.** Os 422 alunos que subiram de Pedra ganharam em média 1,01 ponto de IDA, 0,70 de IEG e 0,46 de IPV. Os 561 que caíram perderam 1,59 de IDA, 0,88 de IEG e 0,86 de IPV. O que mais diferencia as trajetórias é o desempenho, seguido do engajamento. Os dois grupos partiram de IPV parecido (7,48 e 7,67): o nível inicial não distingue quem vai subir de quem vai cair, a variação sim.

-- COMMAND ----------

-- 7e. O IPV de um ano antecipa o que acontece no seguinte?
SELECT CASE WHEN ipv < 6.5 THEN '1. IPV abaixo de 6,5' WHEN ipv < 7.5 THEN '2. IPV de 6,5 a 7,5' WHEN ipv < 8.375 THEN '3. IPV de 7,5 a 8,375' ELSE '4. IPV de 8,375 ou mais' END AS faixa_ipv,
       count(*)                                                                                AS alunos_ano,
       round(100 * avg(CASE WHEN presente_no_ano_seguinte THEN 1.0 ELSE 0.0 END), 1)           AS pct_permaneceu,
       round(avg(inde_ano_seguinte), 2)                                                        AS inde_no_ano_seguinte,
       round(100 * avg(CASE WHEN pedra_ano_seguinte = 'Topázio' THEN 1.0 WHEN pedra_ano_seguinte IS NOT NULL THEN 0.0 END), 1) AS pct_topazio_no_ano_seguinte
FROM passos_gold.fato_aluno_ano
WHERE avaliado AND ano <= 2024 AND fase_harmonizada <= 6
GROUP BY 1
ORDER BY faixa_ipv;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura.** O IPV antecipa o ano seguinte: entre os alunos com IPV abaixo de 6,5, 54,6% permaneceram e 4,0% dos que ficaram chegaram a Topázio. Entre os de IPV de 8,375 ou mais, 83,6% permaneceram e 58,9% estavam em Topázio.

-- COMMAND ----------

-- MAGIC %md
-- MAGIC ## 8. Visão multidimensional
-- MAGIC *Como IDA, IEG, IPS e IPP se relacionam com o INDE? Que combinações estão ligadas aos melhores e aos piores resultados?*

-- COMMAND ----------

-- 8a. Correlação de cada indicador com o INDE, por ano
SELECT ano,
       round(corr(inde, ida), 2) AS inde_x_ida,
       round(corr(inde, ieg), 2) AS inde_x_ieg,
       round(corr(inde, ipv), 2) AS inde_x_ipv,
       round(corr(inde, ipp), 2) AS inde_x_ipp,
       round(corr(inde, ips), 2) AS inde_x_ips,
       round(corr(inde, ian), 2) AS inde_x_ian
FROM passos_gold.fato_aluno_ano
WHERE avaliado
GROUP BY ano
ORDER BY ano;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura.** IDA (0,73 a 0,82), IEG (0,65 a 0,80) e IPV (0,68 a 0,86) são os indicadores mais ligados ao INDE, o que é coerente com os pesos: cada um vale 20% do índice. O IPP ganha força a cada ano (0,44 → 0,74). O IPS é o menos associado (0,22 a 0,48).

-- COMMAND ----------

-- 8b. Perfil médio de cada Pedra (2023 a 2025): em que indicadores as Pedras mais se distanciam
SELECT pedra,
       count(*)              AS alunos_ano,
       round(avg(inde), 2)   AS inde,
       round(avg(ida), 2)    AS ida,
       round(avg(ieg), 2)    AS ieg,
       round(avg(ipv), 2)    AS ipv,
       round(avg(ipp), 2)    AS ipp,
       round(avg(ips), 2)    AS ips,
       round(avg(iaa), 2)    AS iaa,
       round(avg(ian), 2)    AS ian
FROM passos_gold.fato_aluno_ano
WHERE avaliado AND ano >= 2023
GROUP BY pedra, pedra_ordem
ORDER BY pedra_ordem;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura.** Entre Quartzo e Topázio, a maior distância está no IDA (3,58 contra 7,95) e no IEG (6,03 contra 9,49). A menor está na autoavaliação (8,23 contra 9,03): alunos em Quartzo se avaliam quase tão bem quanto os de Topázio.

-- COMMAND ----------

-- 8c. Combinações de IDA, IEG, IPS e IPP (acima ou abaixo da mediana do ano) e o resultado no INDE. Anos 2024 e 2025
WITH medianas AS (
  SELECT ano, median(ida) AS m_ida, median(ieg) AS m_ieg, median(ips) AS m_ips, median(ipp) AS m_ipp
  FROM passos_gold.fato_aluno_ano
  WHERE avaliado AND ano >= 2024
  GROUP BY ano
),
classificado AS (
  SELECT f.inde, f.pedra,
         CASE WHEN f.ida >= m.m_ida THEN 'IDA alto' ELSE 'IDA baixo' END AS c_ida,
         CASE WHEN f.ieg >= m.m_ieg THEN 'IEG alto' ELSE 'IEG baixo' END AS c_ieg,
         CASE WHEN f.ips >= m.m_ips THEN 'IPS alto' ELSE 'IPS baixo' END AS c_ips,
         CASE WHEN f.ipp >= m.m_ipp THEN 'IPP alto' ELSE 'IPP baixo' END AS c_ipp
  FROM passos_gold.fato_aluno_ano f
  JOIN medianas m ON m.ano = f.ano
  WHERE f.avaliado AND f.ipp IS NOT NULL
)
SELECT concat_ws(' · ', c_ida, c_ieg, c_ips, c_ipp)                              AS combinacao,
       count(*)                                                                  AS alunos_ano,
       round(avg(inde), 2)                                                       AS inde_medio,
       round(100 * avg(CASE WHEN pedra = 'Topázio' THEN 1.0 ELSE 0.0 END), 1)    AS pct_topazio,
       round(100 * avg(CASE WHEN pedra = 'Quartzo' THEN 1.0 ELSE 0.0 END), 1)    AS pct_quartzo
FROM classificado
GROUP BY c_ida, c_ieg, c_ips, c_ipp
ORDER BY inde_medio DESC;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura.** Com os quatro indicadores acima da mediana, 82,8% dos alunos estão em Topázio e nenhum em Quartzo. Com os quatro abaixo, 56,4% estão em Quartzo e nenhum em Topázio. Entre os extremos:
-- MAGIC
-- MAGIC * **IDA e IEG altos garantem um bom resultado mesmo com IPS baixo:** 70,2% em Topázio.
-- MAGIC * **IDA e IEG baixos não são compensados por IPS e IPP altos:** 2,2% em Topázio e 9,4% em Quartzo.
-- MAGIC
-- MAGIC O IPS é o indicador que menos muda o resultado.

-- COMMAND ----------

-- 8d. Quando só um dos dois principais indicadores vai bem: IDA x IEG (2023 a 2025)
SELECT CASE WHEN ida >= 7 THEN 'IDA 7 ou mais' ELSE 'IDA abaixo de 7' END  AS desempenho,
       CASE WHEN ieg >= 8 THEN 'IEG 8 ou mais' ELSE 'IEG abaixo de 8' END  AS engajamento,
       count(*)                                                            AS alunos_ano,
       round(avg(inde), 2)                                                 AS inde_medio,
       round(avg(ipv), 2)                                                  AS ipv_medio,
       round(100 * avg(CASE WHEN pedra = 'Topázio' THEN 1.0 ELSE 0.0 END), 1) AS pct_topazio,
       round(100 * avg(CASE WHEN pedra = 'Quartzo' THEN 1.0 ELSE 0.0 END), 1) AS pct_quartzo
FROM passos_gold.fato_aluno_ano
WHERE avaliado AND ano >= 2023
GROUP BY 1, 2
ORDER BY inde_medio DESC;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura.** Chegar a Topázio praticamente exige desempenho **e** engajamento: com os dois altos, 65,7% são Topázio. Com apenas um deles, a parcela cai para cerca de 14%. Com os dois baixos, 34,9% estão em Quartzo e 0,1% em Topázio.

-- COMMAND ----------

-- MAGIC %md
-- MAGIC ## 9. Identificação de situações de risco
-- MAGIC *Que padrões ajudam a identificar alunos que precisam de acompanhamento adicional? Regra de priorização e viabilidade de modelo preditivo.*
-- MAGIC
-- MAGIC A regra está descrita no notebook 03 e gravada em `fato_aluno_ano` (`pontos_de_atencao`, `prioridade_acompanhamento`, `sinais_de_atencao`). Aqui ela é **posta à prova**: o que aconteceu, no ano seguinte, com os alunos de cada faixa. O modelo estatístico está no notebook 07.

-- COMMAND ----------

-- 9a. Cada sinal isolado: o que aconteceu no ano seguinte com quem tinha o sinal (2022 a 2024, fases Alfa a 6)
WITH base AS (
  SELECT *, NOT presente_no_ano_seguinte AS nao_voltou,
         (NOT presente_no_ano_seguinte) OR coalesce(pedra_ano_seguinte = 'Quartzo', false) AS saiu_ou_quartzo
  FROM passos_gold.fato_aluno_ano
  WHERE avaliado AND ano <= 2024 AND fase_harmonizada <= 6
)
SELECT '0. Todos os alunos' AS sinal, count(*) AS alunos_ano, round(100 * avg(CASE WHEN nao_voltou THEN 1.0 ELSE 0.0 END), 1) AS pct_nao_voltou, round(100 * avg(CASE WHEN saiu_ou_quartzo THEN 1.0 ELSE 0.0 END), 1) AS pct_saiu_ou_ficou_em_quartzo FROM base
UNION ALL SELECT '1. IEG abaixo de 7', count(*), round(100 * avg(CASE WHEN nao_voltou THEN 1.0 ELSE 0.0 END), 1), round(100 * avg(CASE WHEN saiu_ou_quartzo THEN 1.0 ELSE 0.0 END), 1) FROM base WHERE ieg < 7
UNION ALL SELECT '2. IEG de 7 a 8', count(*), round(100 * avg(CASE WHEN nao_voltou THEN 1.0 ELSE 0.0 END), 1), round(100 * avg(CASE WHEN saiu_ou_quartzo THEN 1.0 ELSE 0.0 END), 1) FROM base WHERE ieg >= 7 AND ieg < 8
UNION ALL SELECT '3. IEG de 8 a 9', count(*), round(100 * avg(CASE WHEN nao_voltou THEN 1.0 ELSE 0.0 END), 1), round(100 * avg(CASE WHEN saiu_ou_quartzo THEN 1.0 ELSE 0.0 END), 1) FROM base WHERE ieg >= 8 AND ieg < 9
UNION ALL SELECT '4. IEG de 9 a 10 (referência)', count(*), round(100 * avg(CASE WHEN nao_voltou THEN 1.0 ELSE 0.0 END), 1), round(100 * avg(CASE WHEN saiu_ou_quartzo THEN 1.0 ELSE 0.0 END), 1) FROM base WHERE ieg >= 9
UNION ALL SELECT '5. IDA abaixo de 5', count(*), round(100 * avg(CASE WHEN nao_voltou THEN 1.0 ELSE 0.0 END), 1), round(100 * avg(CASE WHEN saiu_ou_quartzo THEN 1.0 ELSE 0.0 END), 1) FROM base WHERE ida < 5
UNION ALL SELECT '6. IPV abaixo de 6,5', count(*), round(100 * avg(CASE WHEN nao_voltou THEN 1.0 ELSE 0.0 END), 1), round(100 * avg(CASE WHEN saiu_ou_quartzo THEN 1.0 ELSE 0.0 END), 1) FROM base WHERE ipv < 6.5
UNION ALL SELECT '7. Defasagem de 2 fases ou mais', count(*), round(100 * avg(CASE WHEN nao_voltou THEN 1.0 ELSE 0.0 END), 1), round(100 * avg(CASE WHEN saiu_ou_quartzo THEN 1.0 ELSE 0.0 END), 1) FROM base WHERE defasagem_harmonizada <= -2
UNION ALL SELECT '8. INDE caiu 0,5 ou mais', count(*), round(100 * avg(CASE WHEN nao_voltou THEN 1.0 ELSE 0.0 END), 1), round(100 * avg(CASE WHEN saiu_ou_quartzo THEN 1.0 ELSE 0.0 END), 1) FROM base WHERE variacao_inde <= -0.5
ORDER BY sinal;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura.** De cada 100 alunos, 28 não voltam no ano seguinte. Entre os que têm IEG abaixo de 7, são 55. Com IDA abaixo de 5 ou IPV abaixo de 6,5, são 45. O engajamento é o sinal mais forte, e por isso vale até 3 pontos na regra. A queda de INDE não aumenta a saída (27,2%), mas aumenta a chance de o aluno ficar em Quartzo: por isso vale 1 ponto.

-- COMMAND ----------

-- 9b. A pontuação ordena os alunos? Resultado no ano seguinte por pontos de atenção
SELECT pontos_de_atencao,
       count(*)                                                                                   AS alunos_ano,
       round(100 * avg(CASE WHEN NOT presente_no_ano_seguinte THEN 1.0 ELSE 0.0 END), 1)          AS pct_nao_voltou,
       round(100 * avg(CASE WHEN presente_no_ano_seguinte AND pedra_ano_seguinte = 'Quartzo' THEN 1.0 WHEN presente_no_ano_seguinte AND pedra_ano_seguinte IS NOT NULL THEN 0.0 END), 1) AS pct_quartzo_entre_os_que_ficaram
FROM passos_gold.fato_aluno_ano
WHERE avaliado AND ano <= 2024 AND fase_harmonizada <= 6
GROUP BY pontos_de_atencao
ORDER BY pontos_de_atencao;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura.** A pontuação ordena os alunos: a saída vai de 14,0% (0 ponto) a 61,0% (5 pontos). Entre os que ficam, a parcela em Quartzo no ano seguinte vai de 1,9% a 42,9%. As faixas de 6 e 7 pontos têm poucos alunos (84 e 6), então oscilam mais.

-- COMMAND ----------

-- 9c. As três faixas de prioridade, ano a ano. 2024 serve de teste: a regra foi desenhada olhando 2022 e 2023
SELECT ano,
       prioridade_acompanhamento,
       count(*)                                                                                    AS alunos,
       round(100 * count(*) / sum(count(*)) OVER (PARTITION BY ano), 1)                            AS pct_dos_alunos,
       round(100 * avg(CASE WHEN NOT presente_no_ano_seguinte THEN 1.0 ELSE 0.0 END), 1)           AS pct_nao_voltou,
       round(100 * sum(CASE WHEN NOT presente_no_ano_seguinte THEN 1 ELSE 0 END) / sum(sum(CASE WHEN NOT presente_no_ano_seguinte THEN 1 ELSE 0 END)) OVER (PARTITION BY ano), 1) AS pct_das_saidas_do_ano,
       round(100 * avg(CASE WHEN (NOT presente_no_ano_seguinte) OR coalesce(pedra_ano_seguinte = 'Quartzo', false) THEN 1.0 ELSE 0.0 END), 1) AS pct_saiu_ou_ficou_em_quartzo
FROM passos_gold.fato_aluno_ano
WHERE avaliado AND ano <= 2024 AND fase_harmonizada <= 6
GROUP BY ano, prioridade_acompanhamento
ORDER BY ano, prioridade_acompanhamento;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura — a regra funciona em um ano que ela não conhecia.** Os cortes foram escolhidos olhando 2022 e 2023. Em 2024, que serve de teste:
-- MAGIC
-- MAGIC * a prioridade **Alta** reuniu 22,2% dos alunos e 39,9% de todas as saídas. Metade deles (50,0%) não voltou em 2025, e 73,0% saíram ou ficaram em Quartzo;
-- MAGIC * a prioridade **Baixa** reuniu metade dos alunos: 15,5% não voltaram.
-- MAGIC
-- MAGIC Um aluno de prioridade Alta teve 3,2 vezes mais chance de sair do que um de prioridade Baixa.
-- MAGIC
-- MAGIC *Limite:* "não voltar" é o aluno não aparecer na base do ano seguinte. A planilha não registra o motivo.

-- COMMAND ----------

-- 9d. A lista de 2025: quantos alunos em cada prioridade, por etapa
SELECT etapa_ensino,
       count(*)                                                 AS alunos_avaliados,
       count_if(prioridade_acompanhamento = '1. Alta')          AS prioridade_alta,
       count_if(prioridade_acompanhamento = '2. Média')         AS prioridade_media,
       count_if(prioridade_acompanhamento = '3. Baixa')         AS prioridade_baixa,
       round(100 * avg(CASE WHEN prioridade_acompanhamento = '1. Alta' THEN 1.0 ELSE 0.0 END), 1) AS pct_alta
FROM passos_gold.fato_aluno_ano
WHERE ano = 2025 AND avaliado
GROUP BY etapa_ensino
ORDER BY etapa_ensino;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura — a lista de 2025.** São 207 alunos em prioridade Alta: 131 nas fases iniciais, 53 nas Fases 3 e 4 e 23 no ensino médio. Nas fases até o 9º ano, quase 1 em cada 4 alunos está em prioridade Alta. No ensino médio, 1 em cada 12.

-- COMMAND ----------

-- 9e. Os sinais mais frequentes entre os alunos de prioridade Alta em 2025
SELECT sinais_de_atencao,
       count(*)              AS alunos,
       round(avg(inde), 2)   AS inde_medio
FROM passos_gold.fato_aluno_ano
WHERE ano = 2025 AND prioridade_acompanhamento = '1. Alta'
GROUP BY sinais_de_atencao
ORDER BY alunos DESC
LIMIT 10;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura.** A combinação mais comum na prioridade Alta junta engajamento baixo, IDA abaixo de 5 e IPV abaixo de 6,5. Dos 207 alunos, 174 têm IDA abaixo de 5, 161 têm IPV abaixo de 6,5 e 126 têm IEG abaixo de 7. O campo `sinais_de_atencao` permite que cada aluno da lista chegue à equipe com o motivo, e não só com a nota.

-- COMMAND ----------

-- MAGIC %md
-- MAGIC ## 10. Efetividade do programa
-- MAGIC *Os indicadores sugerem evolução positiva ao longo de Quartzo, Ágata, Ametista e Topázio? Que evidências sustentam isso e o que impede atribuir as mudanças só ao programa?*

-- COMMAND ----------

-- 10a. Fotografia de cada ano: distribuição das Pedras e INDE médio (alunos avaliados)
SELECT ano,
       count(*)                                                                 AS alunos_avaliados,
       round(avg(inde), 2)                                                      AS inde_medio,
       round(100 * avg(CASE WHEN pedra = 'Quartzo' THEN 1.0 ELSE 0.0 END), 1)   AS pct_quartzo,
       round(100 * avg(CASE WHEN pedra = 'Ágata' THEN 1.0 ELSE 0.0 END), 1)     AS pct_agata,
       round(100 * avg(CASE WHEN pedra = 'Ametista' THEN 1.0 ELSE 0.0 END), 1)  AS pct_ametista,
       round(100 * avg(CASE WHEN pedra = 'Topázio' THEN 1.0 ELSE 0.0 END), 1)   AS pct_topazio,
       round(100 * avg(CASE WHEN inde >= 8 THEN 1.0 ELSE 0.0 END), 1)           AS pct_inde_8_ou_mais
FROM passos_gold.fato_aluno_ano
WHERE avaliado
GROUP BY ano
ORDER BY ano;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura — a fotografia.** O INDE médio subiu de 7,04 (2022) para 7,34, 7,40 e 7,38. A parcela em Topázio dobrou, de 15,1% para 32,0%, e a de Quartzo caiu de 15,3% para 11,8%. Olhando só para isso, a resposta seria "sim, há evolução positiva".
-- MAGIC
-- MAGIC *Cuidado com 2022:* naquele ano os cortes da Pedra seguiram a média e o desvio-padrão do INDE do ano (6,02, 7,04 e 8,05), o que deixa cerca de 15% dos alunos em cada ponta. Com o corte fixo de 8 pontos, 2022 teria 16,7% no patamar de Topázio. A alta até 32,0% continua existindo.

-- COMMAND ----------

-- 10b. Filme: os MESMOS alunos, de um ano para o outro
SELECT transicao,
       count(*)                                                                        AS alunos,
       round(avg(variacao_inde), 2)                                                    AS variacao_media_inde,
       round(1.96 * stddev(variacao_inde) / sqrt(count(*)), 2)                         AS margem_de_erro,
       round(100 * avg(CASE WHEN movimento_pedra = 'Subiu' THEN 1.0 ELSE 0.0 END), 1)  AS pct_subiu_de_pedra,
       round(100 * avg(CASE WHEN movimento_pedra = 'Manteve' THEN 1.0 ELSE 0.0 END), 1) AS pct_manteve,
       round(100 * avg(CASE WHEN movimento_pedra = 'Caiu' THEN 1.0 ELSE 0.0 END), 1)   AS pct_caiu_de_pedra
FROM passos_gold.fato_transicao_anual
GROUP BY transicao
ORDER BY transicao;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura — o filme.** Acompanhando os mesmos alunos, o INDE não sobe: -0,02 e -0,05 (dentro da margem de erro) e -0,22 em 2024 → 2025 (fora da margem). Nas duas primeiras transições, a parcela que sobe de Pedra é igual à que cai (24% e 24%; 24% e 26%). Na última, 15,8% sobem e 32,8% caem.
-- MAGIC
-- MAGIC **A fotografia melhora e o filme não.** As consultas seguintes explicam a diferença.

-- COMMAND ----------

-- 10c. Matriz de transição de Pedra (todas as transições): de cada 100 alunos de uma Pedra, onde estavam no ano seguinte
SELECT pedra_origem,
       count(*)                                                                         AS alunos,
       round(100 * avg(CASE WHEN pedra_destino = 'Quartzo' THEN 1.0 ELSE 0.0 END), 1)   AS foi_para_quartzo,
       round(100 * avg(CASE WHEN pedra_destino = 'Ágata' THEN 1.0 ELSE 0.0 END), 1)     AS foi_para_agata,
       round(100 * avg(CASE WHEN pedra_destino = 'Ametista' THEN 1.0 ELSE 0.0 END), 1)  AS foi_para_ametista,
       round(100 * avg(CASE WHEN pedra_destino = 'Topázio' THEN 1.0 ELSE 0.0 END), 1)   AS foi_para_topazio,
       round(avg(variacao_inde), 2)                                                     AS variacao_media_inde
FROM passos_gold.fato_transicao_anual
GROUP BY pedra_origem
ORDER BY CASE pedra_origem WHEN 'Quartzo' THEN 1 WHEN 'Ágata' THEN 2 WHEN 'Ametista' THEN 3 ELSE 4 END;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura.** Metade dos alunos mantém a Pedra de um ano para o outro. Quem está em Quartzo sobe em média 0,47 ponto de INDE, e quem está em Topázio cai 0,24. Parte disso é regressão à média: notas extremas tendem a voltar para o centro, com ou sem programa. Por isso "metade dos alunos em Quartzo subiu de Pedra" não pode ser lido, sozinho, como efeito do programa.

-- COMMAND ----------

-- 10d. Quem fica e quem sai: permanência no ano seguinte por Pedra (fases Alfa a 6)
SELECT pedra,
       count(*)                                                                          AS alunos_ano,
       round(100 * avg(CASE WHEN presente_no_ano_seguinte THEN 1.0 ELSE 0.0 END), 1)     AS pct_permaneceu,
       round(100 * avg(CASE WHEN ano = 2022 THEN CASE WHEN presente_no_ano_seguinte THEN 1.0 ELSE 0.0 END END), 1) AS pct_permaneceu_2022,
       round(100 * avg(CASE WHEN ano = 2023 THEN CASE WHEN presente_no_ano_seguinte THEN 1.0 ELSE 0.0 END END), 1) AS pct_permaneceu_2023,
       round(100 * avg(CASE WHEN ano = 2024 THEN CASE WHEN presente_no_ano_seguinte THEN 1.0 ELSE 0.0 END END), 1) AS pct_permaneceu_2024
FROM passos_gold.fato_aluno_ano
WHERE avaliado AND ano <= 2024 AND fase_harmonizada <= 6
GROUP BY pedra, pedra_ordem
ORDER BY pedra_ordem;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura — quem fica e quem sai.** A permanência depende da Pedra: 86,3% dos alunos em Topázio voltam no ano seguinte, contra 44,4% dos alunos em Quartzo. A cada ano, a base perde mais alunos de nota baixa do que de nota alta. Isso melhora a fotografia mesmo que ninguém evolua.

-- COMMAND ----------

-- 10e. Quem entra: INDE dos novatos x veteranos em cada ano
SELECT ano,
       count_if(ingressante_no_ano)                                 AS novatos,
       round(avg(CASE WHEN ingressante_no_ano THEN inde END), 2)    AS inde_novatos,
       count_if(NOT ingressante_no_ano)                             AS veteranos,
       round(avg(CASE WHEN NOT ingressante_no_ano THEN inde END), 2) AS inde_veteranos
FROM passos_gold.fato_aluno_ano
WHERE avaliado
GROUP BY ano
ORDER BY ano;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura — quem entra.** Os novatos entram com INDE igual ou maior que o dos veteranos: 7,52 contra 7,23 em 2023, e empate nos outros anos. A entrada de novos alunos não puxa a média para baixo.

-- COMMAND ----------

-- 10f. Mais tempo de casa, INDE maior? INDE médio por anos no programa
SELECT CASE WHEN anos_no_programa >= 5 THEN '5 ou mais' ELSE CAST(anos_no_programa AS STRING) END AS anos_no_programa,
       count(*)                                                    AS alunos_ano,
       round(avg(inde), 2)                                         AS inde_medio,
       round(avg(CASE WHEN ano = 2022 THEN inde END), 2)           AS inde_2022,
       round(avg(CASE WHEN ano = 2023 THEN inde END), 2)           AS inde_2023,
       round(avg(CASE WHEN ano = 2024 THEN inde END), 2)           AS inde_2024,
       round(avg(CASE WHEN ano = 2025 THEN inde END), 2)           AS inde_2025
FROM passos_gold.fato_aluno_ano
WHERE avaliado
GROUP BY 1
ORDER BY 1;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura.** Se o programa elevasse o INDE a cada ano de permanência, alunos com mais tempo de casa teriam INDE maior. Não é o que a base mostra: 7,33 no primeiro, no segundo e no terceiro ano, 7,18 no quarto e 7,13 no quinto. O grupo de 5 anos ou mais (7,32) é formado por quem resistiu à saída.

-- COMMAND ----------

-- 10g. Trajetória de quem foi avaliado nos quatro anos (2022 a 2025): a coorte mais longa
SELECT f.ano,
       count(*)                                                                 AS alunos,
       round(avg(f.inde), 2)                                                    AS inde_medio,
       round(avg(f.ida), 2)                                                     AS ida_medio,
       round(avg(f.ieg), 2)                                                     AS ieg_medio,
       round(100 * avg(CASE WHEN f.pedra = 'Topázio' THEN 1.0 ELSE 0.0 END), 1) AS pct_topazio,
       round(100 * avg(CASE WHEN f.nivel_defasagem_harmonizado = 'Em fase' THEN 1.0 ELSE 0.0 END), 1) AS pct_em_fase_harmonizado
FROM passos_gold.fato_aluno_ano f
WHERE f.avaliado
  AND f.id_aluno IN (SELECT id_aluno FROM passos_gold.fato_aluno_ano WHERE avaliado GROUP BY id_aluno HAVING count(*) = 4)
GROUP BY f.ano
ORDER BY f.ano;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Leitura — a coorte mais longa.** Os 322 alunos avaliados nos quatro anos têm INDE estável (7,52 → 7,53 → 7,59 → 7,45) e IDA em queda (6,93 → 6,12), pelo motivo visto na pergunta 2. O que muda de forma consistente é a adequação de nível: de 36,6% para 75,8% em fase.
-- MAGIC
-- MAGIC **Resposta à pergunta 10**
-- MAGIC
-- MAGIC * **Há evidência de evolução positiva** na adequação de nível: os mesmos alunos recuperam atraso em todos os anos.
-- MAGIC * **Não há evidência de evolução do INDE** entre os alunos que permanecem. A melhora na distribuição das Pedras vem, em boa parte, de quem fica e de quem sai.
-- MAGIC
-- MAGIC **O que impede atribuir as mudanças só ao programa**
-- MAGIC
-- MAGIC 1. Não há grupo de comparação (alunos parecidos fora do programa).
-- MAGIC 2. A permanência é seletiva: saem mais os alunos de nota baixa.
-- MAGIC 3. Regressão à média nas pontas.
-- MAGIC 4. Os instrumentos mudam: Pedra de 2022, IPS e autoavaliação de 2023, fases de 2025.
-- MAGIC 5. O IDA não é comparável entre fases.
-- MAGIC 6. São só quatro anos, e 42% dos alunos aparecem em um único ano.

-- COMMAND ----------

-- MAGIC %md
-- MAGIC ## 11. Insights, oportunidades e criatividade analítica
-- MAGIC *Descobertas que as perguntas anteriores não cobrem.*

-- COMMAND ----------

-- 11a. O erro silencioso do RA: se 2025 fosse cruzado com 2024 pelo RA da planilha
SELECT count(*)                                                                               AS ras_iguais_em_2024_e_2025,
       round(100 * avg(CASE WHEN a.ano_nascimento = b.ano_nascimento THEN 1.0 ELSE 0.0 END), 1) AS pct_mesmo_ano_de_nascimento,
       round(100 * avg(CASE WHEN a.genero = b.genero THEN 1.0 ELSE 0.0 END), 1)                 AS pct_mesmo_genero,
       round(avg(b.inde - a.inde), 2)                                                          AS variacao_inde_que_seria_calculada_errada
FROM passos_silver.pede_padronizado a
JOIN passos_silver.pede_padronizado b ON b.ra_origem = a.ra_origem AND b.ano = 2025
WHERE a.ano = 2024;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Insight 1 — o erro silencioso do RA.** Se 2025 fosse cruzado com 2024 pelo RA da planilha, 621 "alunos" seriam encontrados, mas só 6,3% com o mesmo ano de nascimento. A variação de INDE calculada assim seria +0,01. A variação real, com o de-para, é -0,22. O erro não gera mensagem nenhuma e esconde justamente a queda. **Oportunidade:** manter um identificador único e permanente do aluno em todas as edições do PEDE.

-- COMMAND ----------

-- 11b. Escola pública x privada com bolsa: a distância entre os dois grupos dentro do programa (2025)
SELECT tipo_instituicao,
       count(*)                                                                 AS alunos,
       round(avg(inde), 2)                                                      AS inde_medio,
       round(avg(ida), 2)                                                       AS ida_medio,
       round(avg(ieg), 2)                                                       AS ieg_medio,
       round(100 * avg(CASE WHEN pedra = 'Topázio' THEN 1.0 ELSE 0.0 END), 1)   AS pct_topazio,
       round(100 * avg(CASE WHEN prioridade_acompanhamento = '1. Alta' THEN 1.0 ELSE 0.0 END), 1) AS pct_prioridade_alta
FROM passos_gold.fato_aluno_ano
WHERE ano = 2025 AND avaliado AND tipo_instituicao IN ('Pública', 'Privada com bolsa ou parceria')
GROUP BY tipo_instituicao
ORDER BY alunos DESC;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Insight 2 — dois programas dentro do programa.** Em 2025, os alunos de escola privada com bolsa ou parceria têm INDE de 8,49 e 75,0% em Topázio. Os de escola pública têm 7,20 e 25,2%. Nenhum bolsista está em prioridade Alta, contra 22,7% dos alunos de escola pública. **Oportunidade:** separar os dois grupos em qualquer meta ou comparação. A bolsa pode ser causa (escola melhor) ou consequência (só os melhores são indicados), e a base não permite distinguir.

-- COMMAND ----------

-- 11c. Matemática, Português e Inglês: onde o IDA perde pontos (2025, por etapa)
SELECT etapa_ensino,
       count(*)                           AS alunos,
       round(avg(nota_matematica), 2)     AS matematica,
       round(avg(nota_portugues), 2)      AS portugues,
       round(avg(nota_ingles), 2)         AS ingles,
       round(100 * avg(CASE WHEN nota_matematica < 5 THEN 1.0 WHEN nota_matematica IS NOT NULL THEN 0.0 END), 1) AS pct_matematica_abaixo_de_5,
       round(100 * avg(CASE WHEN nota_portugues < 5 THEN 1.0 WHEN nota_portugues IS NOT NULL THEN 0.0 END), 1)   AS pct_portugues_abaixo_de_5
FROM passos_gold.fato_aluno_ano
WHERE ano = 2025 AND avaliado AND publico_escolar
GROUP BY etapa_ensino
ORDER BY etapa_ensino;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Insight 3 — Matemática é o gargalo.** Em 2025, de 34% a 40% dos alunos têm nota de Matemática abaixo de 5 em todas as etapas. Em Português, a parcela cai para 11,5% no ensino médio. **Oportunidade:** reforço de Matemática nas Fases 3 e 4, que têm o IDA mais baixo e estável do programa.

-- COMMAND ----------

-- 11d. Novatos: o primeiro ano é o de maior risco de saída?
SELECT CASE WHEN anos_no_programa = 0 THEN '1. Novato (primeiro ano)' WHEN anos_no_programa = 1 THEN '2. Segundo ano' WHEN anos_no_programa = 2 THEN '3. Terceiro ano' ELSE '4. Quatro anos ou mais' END AS tempo_de_casa,
       count(*)                                                                               AS alunos_ano,
       round(100 * avg(CASE WHEN NOT presente_no_ano_seguinte THEN 1.0 ELSE 0.0 END), 1)      AS pct_nao_voltou,
       round(avg(ieg), 2)                                                                     AS ieg_medio,
       round(100 * avg(CASE WHEN prioridade_acompanhamento = '1. Alta' THEN 1.0 ELSE 0.0 END), 1) AS pct_prioridade_alta
FROM passos_gold.fato_aluno_ano
WHERE avaliado AND ano <= 2024 AND fase_harmonizada <= 6
GROUP BY 1
ORDER BY tempo_de_casa;

-- COMMAND ----------

-- MAGIC %md
-- MAGIC **Insight 4 — o primeiro ano é o de maior saída, e a regra enxerga menos os novatos.** 32,0% dos novatos não voltam no segundo ano, contra 22,6% a 26,5% nos anos seguintes. Mas só 13,8% dos novatos caem em prioridade Alta, porque ainda não têm histórico de queda de INDE. **Oportunidade:** acompanhamento próprio para o primeiro ano, com atenção ao engajamento nos primeiros meses.
-- MAGIC
-- MAGIC ---
-- MAGIC
-- MAGIC ## Recomendações priorizadas
-- MAGIC
-- MAGIC | # | Ação | Evidência | Impacto | Viabilidade |
-- MAGIC |---|---|---|---|---|
-- MAGIC | 1 | Acompanhar a lista de 207 alunos de prioridade Alta de 2025, começando pelo engajamento | Em 2024, metade dos alunos nessa faixa não voltou | Alto | Alta: a lista já está na camada Gold |
-- MAGIC | 2 | Tratar autoavaliação não respondida como dado ausente, não como zero | 155 de 186 alunos mudariam de Pedra em 2023 | Alto | Alta: mudança de regra de cálculo |
-- MAGIC | 3 | Manter um identificador único do aluno entre as edições do PEDE | Sem o de-para, a comparação com 2025 fica errada | Alto | Alta |
-- MAGIC | 4 | Publicar o IAN de 2025 também pela régua anterior, no ano de transição | 41,8% em fase pela régua nova, 66,5% pela anterior | Médio | Alta: cálculo já feito |
-- MAGIC | 5 | Acompanhamento próprio para novatos | 32% não voltam no segundo ano | Alto | Média: exige rotina nova |
-- MAGIC | 6 | Reforço de Matemática nas Fases 3 e 4 | 40% com nota abaixo de 5 | Alto | Média |
-- MAGIC | 7 | Reforçar a passagem de fase nas séries iniciais (do Alfa para as Fases 1 e 2), com nivelamento no início do ano | Em 2025, o IDA de quem avançou de fase caiu 0,64 ponto, contra 0,20 de quem ficou; a queda se concentra em quem vinha do Alfa e das Fases 1 e 2 | Alto | Média |
-- MAGIC | 8 | Rever os 43 alunos "em fase com IPP baixo" e os 36 "defasados com IPP alto" | Indicadores em direções opostas | Médio | Alta: listas nominais |
-- MAGIC | 9 | Voltar a registrar Ponto de Virada, indicação de bolsa e recomendação da psicologia | Só existem em 2022 | Médio | Média |
-- MAGIC | 10 | Registrar o motivo da saída do aluno | Hoje a saída só é inferida pela ausência na base | Alto | Média |
-- MAGIC | 11 | Documentar mudanças de instrumento (IPS de 2023, cortes de Pedra) | Séries com quebra sem explicação | Médio | Alta |
