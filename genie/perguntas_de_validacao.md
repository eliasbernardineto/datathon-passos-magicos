# Perguntas de validação do Genie e SQL de referência

> Documento gerado por `tests/gerar_documentacao.py`. Não edite à mão: altere o notebook de origem e gere de novo.

Estas perguntas são gravadas como *benchmarks* do agente (notebook 08) e executadas pela API no notebook 10. O resultado esperado abaixo vem do SQL de referência rodado sobre a camada Gold. A comparação com as respostas do Genie está em [docs/validacao_genie.md](../docs/validacao_genie.md).

## V01 · Qual foi o percentual de alunos em fase em cada ano, na régua comparável entre anos?

**O que testa:** Usar a defasagem harmonizada, e não a régua oficial, que mudou em 2025, e calcular só sobre avaliados.

```sql
SELECT ano,
       ROUND(100 * AVG(CASE WHEN nivel_defasagem_harmonizado = 'Em fase' THEN 1.0 ELSE 0.0 END), 1) AS pct_em_fase
FROM workspace.passos_gold.fato_aluno_ano
WHERE avaliado
GROUP BY ano
ORDER BY ano
```

**Resultado esperado:** `[[2022, "30.1"], [2023, "41.6"], [2024, "49.3"], [2025, "66.5"]]`

## V02 · Em 2025, quantos alunos há em cada nível de defasagem pela régua oficial do ano?

**O que testa:** Distinguir a régua oficial (nivel_defasagem) da comparável quando a pergunta pede a oficial.

```sql
SELECT nivel_defasagem,
       COUNT(DISTINCT id_aluno) AS alunos
FROM workspace.passos_gold.fato_aluno_ano
WHERE ano = 2025
GROUP BY nivel_defasagem
ORDER BY nivel_defasagem
```

**Resultado esperado:** `[["Em fase", 444], ["Moderada", 543], ["Severa", 74]]`

## V03 · Considerando só os alunos avaliados em 2024 e também em 2025, qual foi a variação média do IDA?

**O que testa:** Evolução dos mesmos alunos: usar a tabela de transições, e não a diferença entre as médias gerais.

```sql
SELECT ROUND(AVG(variacao_ida), 2) AS variacao_media_ida
FROM workspace.passos_gold.fato_transicao_anual
WHERE ano_origem = 2024 AND ano_destino = 2025
```

**Resultado esperado:** `[[-0.56]]`

## V04 · Qual é o IDA médio em cada faixa de engajamento?

**O que testa:** Agrupar pela faixa pronta (faixa_ieg) e usar média.

```sql
SELECT faixa_ieg,
       ROUND(AVG(ida), 2) AS ida_medio
FROM workspace.passos_gold.fato_aluno_ano
WHERE avaliado
GROUP BY faixa_ieg
ORDER BY faixa_ieg
```

**Resultado esperado:** `[["1. Abaixo de 7", 4.45], ["2. De 7 a 8", 5.6], ["3. De 8 a 9", 6.32], ["4. De 9 a 10", 7.14]]`

## V05 · Qual a correlação entre engajamento (IEG) e desempenho (IDA) em cada ano?

**O que testa:** Usar a função de correlação por ano.

```sql
SELECT ano,
       ROUND(CORR(ieg, ida), 2) AS correlacao_ieg_ida
FROM workspace.passos_gold.fato_aluno_ano
WHERE avaliado
GROUP BY ano
ORDER BY ano
```

**Resultado esperado:** `[[2022, 0.56], [2023, 0.46], [2024, 0.55], [2025, 0.61]]`

## V06 · Em cada ano, que percentual dos alunos avaliados tem autoavaliação muito acima do desempenho?

**O que testa:** Reconhecer o valor da categoria em perfil_autoavaliacao e calcular o percentual só sobre avaliados.

```sql
SELECT ano,
       ROUND(100 * AVG(CASE WHEN perfil_autoavaliacao = 'Percepção muito acima do desempenho' THEN 1.0 ELSE 0.0 END), 1) AS pct_muito_acima
FROM workspace.passos_gold.fato_aluno_ano
WHERE avaliado
GROUP BY ano
ORDER BY ano
```

**Resultado esperado:** `[[2022, "35.8"], [2023, "21.7"], [2024, "35.3"], [2025, "41.3"]]`

## V07 · Qual foi o IPS médio em cada ano?

**O que testa:** Média simples; a resposta deve alertar para a quebra de 2023.

```sql
SELECT ano,
       ROUND(AVG(ips), 2) AS ips_medio
FROM workspace.passos_gold.fato_aluno_ano
WHERE avaliado
GROUP BY ano
ORDER BY ano
```

**Resultado esperado:** `[[2022, 6.91], [2023, 5.13], [2024, 6.83], [2025, 6.77]]`

## V08 · Em 2025, qual o IPP médio dos alunos em fase e dos alunos defasados, na régua comparável?

**O que testa:** Agrupar Moderada e Severa como defasados, usando a régua comparável.

```sql
SELECT CASE WHEN nivel_defasagem_harmonizado = 'Em fase' THEN 'Em fase' ELSE 'Defasado' END AS situacao,
       ROUND(AVG(ipp), 2) AS ipp_medio
FROM workspace.passos_gold.fato_aluno_ano
WHERE ano = 2025 AND avaliado
GROUP BY CASE WHEN nivel_defasagem_harmonizado = 'Em fase' THEN 'Em fase' ELSE 'Defasado' END
ORDER BY situacao
```

**Resultado esperado:** `[["Defasado", 7.34], ["Em fase", 7.79]]`

## V09 · Qual o percentual de alunos na Pedra Topázio em cada ano?

**O que testa:** Percentual sobre os alunos avaliados, e não sobre todos os alunos da base.

```sql
SELECT ano,
       ROUND(100 * AVG(CASE WHEN pedra = 'Topázio' THEN 1.0 ELSE 0.0 END), 1) AS pct_topazio
FROM workspace.passos_gold.fato_aluno_ano
WHERE avaliado
GROUP BY ano
ORDER BY ano
```

**Resultado esperado:** `[[2022, "15.1"], [2023, "24.9"], [2024, "30.9"], [2025, "32.0"]]`

## V10 · Quantos alunos estão em cada prioridade de acompanhamento em 2025?

**O que testa:** Contagem por categoria no ano mais recente.

```sql
SELECT prioridade_acompanhamento,
       COUNT(DISTINCT id_aluno) AS alunos
FROM workspace.passos_gold.fato_aluno_ano
WHERE ano = 2025 AND avaliado
GROUP BY prioridade_acompanhamento
ORDER BY prioridade_acompanhamento
```

**Resultado esperado:** `[["1. Alta", 207], ["2. Média", 226], ["3. Baixa", 628]]`

## V11 · Qual a taxa de permanência no ano seguinte para cada prioridade de acompanhamento?

**O que testa:** Permanência: só avaliados, fases Alfa a 6 e anos com ano seguinte conhecido.

```sql
SELECT prioridade_acompanhamento,
       ROUND(100 * AVG(CASE WHEN presente_no_ano_seguinte THEN 1.0 ELSE 0.0 END), 1) AS taxa_permanencia
FROM workspace.passos_gold.fato_aluno_ano
WHERE avaliado
  AND fase_harmonizada <= 6
  AND presente_no_ano_seguinte IS NOT NULL
GROUP BY prioridade_acompanhamento
ORDER BY prioridade_acompanhamento
```

**Resultado esperado:** `[["1. Alta", "48.2"], ["2. Média", "68.1"], ["3. Baixa", "82.6"]]`

## V12 · De 2024 para 2025, quantos alunos subiram, mantiveram ou caíram de Pedra?

**O que testa:** Movimento de Pedra dos mesmos alunos em uma transição específica.

```sql
SELECT movimento_pedra,
       COUNT(*) AS alunos
FROM workspace.passos_gold.fato_transicao_anual
WHERE ano_origem = 2024 AND ano_destino = 2025
GROUP BY movimento_pedra
ORDER BY movimento_pedra
```

**Resultado esperado:** `[["Caiu", 247], ["Manteve", 387], ["Subiu", 119]]`

## V13 · Qual a taxa de permanência no ano seguinte por Pedra?

**O que testa:** Permanência por categoria ordenada, com as mesmas restrições da V11.

```sql
SELECT pedra,
       ROUND(100 * AVG(CASE WHEN presente_no_ano_seguinte THEN 1.0 ELSE 0.0 END), 1) AS taxa_permanencia
FROM workspace.passos_gold.fato_aluno_ano
WHERE avaliado
  AND fase_harmonizada <= 6
  AND presente_no_ano_seguinte IS NOT NULL
GROUP BY pedra, pedra_ordem
ORDER BY pedra_ordem
```

**Resultado esperado:** `[["Quartzo", "44.4"], ["Ágata", "63.4"], ["Ametista", "77.1"], ["Topázio", "86.3"]]`

## V14 · Em 2025, qual o INDE médio por tipo de escola?

**O que testa:** Reconhecer 'tipo de escola' como tipo_instituicao.

```sql
SELECT tipo_instituicao,
       ROUND(AVG(inde), 2) AS inde_medio
FROM workspace.passos_gold.fato_aluno_ano
WHERE ano = 2025 AND avaliado
GROUP BY tipo_instituicao
ORDER BY inde_medio DESC
```

**Resultado esperado:** `[["Não informado", 8.58], ["Privada com bolsa ou parceria", 8.49], ["Outra situação", 8.4], ["Privada", 7.89], ["Pública", 7.2]]`

## V15 · Quantos alunos novatos de 2024 não voltaram em 2025?

**O que testa:** Combinar novato, permanência e as restrições de fase.

```sql
SELECT COUNT(DISTINCT id_aluno) AS novatos_que_nao_voltaram
FROM workspace.passos_gold.fato_aluno_ano
WHERE ano = 2024
  AND avaliado
  AND ingressante_no_ano
  AND fase_harmonizada <= 6
  AND presente_no_ano_seguinte = false
```

**Resultado esperado:** `[[107]]`
