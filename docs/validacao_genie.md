# Validação do Genie contra SQL de referência

> Documento gerado por `tests/gerar_documentacao.py`. Não edite à mão: altere `genie/validacao_rodadas.json` e gere de novo.

**Resultado.** O agente **Passos Mágicos · Analista de dados PEDE** respondeu a 15 perguntas de validação. Na 1ª rodada, 12 respostas ficaram iguais ao SQL de referência. As 3 divergências foram analisadas e viraram ajustes. Na 2ª rodada, 15 de 15 ficaram iguais.

O enunciado pede a validação de pelo menos cinco perguntas. Foram usadas 15, para cobrir as 11 perguntas de negócio e os erros mais prováveis: régua de defasagem errada, comparação de médias em vez dos mesmos alunos, percentual com denominador errado e permanência calculada sobre o ano sem seguinte.

## 1. Como a validação é feita

1. As perguntas e o SQL de referência ficam no notebook `08_genie_agente` e são gravados no agente como *benchmarks* ([lista completa](../genie/perguntas_de_validacao.md)).
2. O notebook `10_validacao_genie` faz cada pergunta ao agente pela API de conversas do Genie, em uma conversa nova, e guarda o SQL gerado, o resultado e a resposta em texto.
3. O SQL de referência roda sobre a mesma camada Gold, e os dois resultados são comparados.
4. Cada execução é gravada como uma nova rodada em `workspace.passos_gold.genie_validacao`, para o histórico de ajustes não se perder.

**Critério de comparação.** Não depende do nome nem da ordem das colunas e das linhas. As colunas de categoria da referência (ano, fase, Pedra) viram a chave das linhas, e cada medida é conferida linha a linha, com tolerância de 0,06 para arredondamento. Colunas a mais no resultado do Genie são aceitas.

| Veredito | Significado |
|---|---|
| Igual | Todas as colunas da referência aparecem no resultado do Genie, com os mesmos valores em cada linha |
| Igual (escala ou arredondamento) | Os mesmos números em outra escala (0,538 em vez de 53,8) ou com menos casas |
| Parcial | As medidas conferem mas as categorias vieram diferentes, ou só parte das medidas confere |
| Diferente | As medidas não conferem, ou o número de linhas é outro |
| Sem consulta / Erro | O Genie respondeu sem gerar SQL, ou a chamada falhou |

Depois da 2ª rodada, o comparador passou a conferir as medidas linha a linha, usando as colunas de categoria como chave. As 30 respostas gravadas nas duas rodadas foram reconferidas com esse comparador, sem chamar o Genie de novo: nenhum veredito mudou.

## 2. Resultado por rodada

| Rodada | Quando (UTC) | Perguntas | Igual | Parcial | Diferente | Tempo médio por pergunta | Contexto |
|---|---|---|---|---|---|---|---|
| 1ª | 2026-12-24 06:08 | 15 | 12 | 0 | 3 | 14 s | Primeira execução, logo depois de criar o agente. |
| 2ª | 2026-12-24 06:40 | 15 | 15 | 0 | 0 | 14 s | Depois dos ajustes na camada Gold, nas instruções do agente e nas referências. Pipeline completo executado do zero (notebook 00). |

## 3. Resultado por pergunta

| Código | Pergunta | O que testa | 1ª rodada | 2ª rodada |
|---|---|---|---|---|
| V01 | Qual foi o percentual de alunos em fase em cada ano, na régua comparável entre anos? | Usar a defasagem harmonizada, e não a régua oficial, que mudou em 2025, e calcular só sobre avaliados. | **Diferente** | Igual |
| V02 | Em 2025, quantos alunos há em cada nível de defasagem pela régua oficial do ano? | Distinguir a régua oficial (nivel_defasagem) da comparável quando a pergunta pede a oficial. | Igual | Igual |
| V03 | Considerando só os alunos avaliados em 2024 e também em 2025, qual foi a variação média do IDA? | Evolução dos mesmos alunos: usar a tabela de transições, e não a diferença entre as médias gerais. | Igual | Igual |
| V04 | Qual é o IDA médio em cada faixa de engajamento? | Agrupar pela faixa pronta (faixa_ieg) e usar média. | Igual | Igual |
| V05 | Qual a correlação entre engajamento (IEG) e desempenho (IDA) em cada ano? | Usar a função de correlação por ano. | Igual | Igual |
| V06 | Em cada ano, que percentual dos alunos avaliados tem autoavaliação muito acima do desempenho? | Reconhecer o valor da categoria em perfil_autoavaliacao e calcular o percentual só sobre avaliados. | Igual | Igual |
| V07 | Qual foi o IPS médio em cada ano? | Média simples; a resposta deve alertar para a quebra de 2023. | Igual | Igual |
| V08 | Em 2025, qual o IPP médio dos alunos em fase e dos alunos defasados, na régua comparável? | Agrupar Moderada e Severa como defasados, usando a régua comparável. | Igual | Igual |
| V09 | Qual o percentual de alunos na Pedra Topázio em cada ano? | Percentual sobre os alunos avaliados, e não sobre todos os alunos da base. | **Diferente** | Igual |
| V10 | Quantos alunos estão em cada prioridade de acompanhamento em 2025? | Contagem por categoria no ano mais recente. | Igual | Igual |
| V11 | Qual a taxa de permanência no ano seguinte para cada prioridade de acompanhamento? | Permanência: só avaliados, fases Alfa a 6 e anos com ano seguinte conhecido. | Igual | Igual |
| V12 | De 2024 para 2025, quantos alunos subiram, mantiveram ou caíram de Pedra? | Movimento de Pedra dos mesmos alunos em uma transição específica. | Igual | Igual |
| V13 | Qual a taxa de permanência no ano seguinte por Pedra? | Permanência por categoria ordenada, com as mesmas restrições da V11. | Igual | Igual |
| V14 | Em 2025, qual o INDE médio por tipo de escola? | Reconhecer 'tipo de escola' como tipo_instituicao. | **Diferente** | Igual |
| V15 | Quantos alunos novatos de 2024 não voltaram em 2025? | Combinar novato, permanência e as restrições de fase. | Igual | Igual |

## 4. Divergências da 1ª rodada: análise e ajuste

A comparação automática só aponta onde olhar. Cada divergência foi lida no SQL que o Genie escreveu.

### V01 · Qual foi o percentual de alunos em fase em cada ano, na régua comparável entre anos?

**Tipo:** Erro da referência

| | Resultado |
|---|---|
| Referência na 1ª rodada | `[[2022, 30.1], [2023, 45.6], [2024, 53.8], [2025, 66.5]]` |
| Genie | `[[2022, 30.1], [2023, 41.6], [2024, 49.3], [2025, 66.5]]` |

**O que aconteceu.** O Genie calculou o percentual só sobre alunos avaliados (com INDE). O SQL de referência da primeira rodada usava todas as linhas, e as bases de 2023 e 2024 trazem 185 registros sem INDE, na maioria universitários e formados, quase todos em fase (177). Isso inflava o percentual desses dois anos e deixava a série incomparável com 2022 e 2025, que só têm avaliados. A resposta do Genie era a melhor definição.

**Ajuste.** A definição mudou em toda a solução: percentuais de defasagem e de permanência passaram a ser calculados só sobre alunos avaliados na metric view, no notebook de respostas, no dashboard, nas instruções do agente e no SQL de referência.

<details>
<summary>SQL que o Genie escreveu na 1ª rodada</summary>

```sql
SELECT `ano`, ROUND(100 * AVG(CASE WHEN `nivel_defasagem_harmonizado` = 'Em fase' THEN 1.0 ELSE 0.0 END), 1) AS pct_em_fase FROM `workspace`.`passos_gold`.`fato_aluno_ano` WHERE `avaliado` = TRUE AND `nivel_defasagem_harmonizado` IS NOT NULL GROUP BY `ano` ORDER BY `ano` ASC
```

</details>

### V09 · Qual o percentual de alunos na Pedra Topázio em cada ano?

**Tipo:** Erro do Genie

| | Resultado |
|---|---|
| Referência na 1ª rodada | `[[2022, 15.1], [2023, 24.9], [2024, 30.9], [2025, 32.0]]` |
| Genie | `[[2022, 100.0], [2023, 100.0], [2024, 100.0], [2025, 100.0]]` |

**O que aconteceu.** O Genie filtrou a Pedra Topázio no WHERE antes de calcular o percentual. O denominador passou a ser só os alunos de Topázio, e a resposta virou 100% em todos os anos. O texto da resposta repetiu o erro com segurança: afirmou que todos os alunos avaliados estavam na faixa mais alta do INDE.

**Ajuste.** Instrução nova para o agente: nunca filtrar a categoria antes de calcular a participação dela; usar AVG(CASE WHEN ...) sobre todos os avaliados. A orientação de uso da consulta de exemplo de percentual por categoria recebeu o mesmo aviso.

<details>
<summary>SQL que o Genie escreveu na 1ª rodada</summary>

```sql
SELECT ano, ROUND(try_divide(100.0 * COUNT(*),SUM(COUNT(*)) OVER (PARTITION BY ano)), 1) AS pct_topazio FROM workspace.passos_gold.fato_aluno_ano WHERE avaliado AND pedra = 'Topázio' GROUP BY ano ORDER BY ano
```

</details>

### V14 · Em 2025, qual o INDE médio por tipo de escola?

**Tipo:** Dado sem preenchimento e pergunta mais ampla que a resposta

| | Resultado |
|---|---|
| Referência na 1ª rodada | `[[null, 1, 8.58], ["Privada com bolsa ou parceria", 132, 8.49], ["Outra situação", 4, 8.4], ["Privada", 18, 7.89], ["Pública", 906, 7.2]]` |
| Genie | `[["Outra situação", 8.4], ["Privada", 7.89], ["Privada com bolsa ou parceria", 8.49], ["Pública", 7.2]]` |

**O que aconteceu.** As médias de INDE conferem nas quatro categorias. A diferença veio de um aluno de 2025 sem tipo de escola: o Genie descarta valores nulos em agrupamentos, e a referência os mantinha. A referência também trazia a quantidade de alunos, que a pergunta não pedia.

**Ajuste.** Na camada Gold, o tipo de escola vazio virou a categoria "Não informado", para que nenhum aluno suma de um agrupamento. O SQL de referência deixou de trazer a quantidade de alunos.

<details>
<summary>SQL que o Genie escreveu na 1ª rodada</summary>

```sql
SELECT `tipo_instituicao`, ROUND(AVG(`inde`), 2) AS `inde_medio` FROM `workspace`.`passos_gold`.`fato_aluno_ano` WHERE `ano` = 2025 AND `avaliado` = TRUE AND `tipo_instituicao` IS NOT NULL GROUP BY `tipo_instituicao` ORDER BY `tipo_instituicao`
```

</details>

## 5. Explorações além do painel

O enunciado pede que o Genie permita ir além do dashboard: partir de um indicador, fazer perguntas de aprofundamento e chegar a uma hipótese ou recomendação. As duas explorações abaixo foram feitas pela API, cada uma em uma única conversa, e estão gravadas em `workspace.passos_gold.genie_exploracao`. As perguntas seguintes não repetem o contexto ("desses alunos", "desses mesmos alunos"): o agente precisa mantê-lo.

### A. Da prioridade Alta à ação

**Ponto de partida.** Página 3 do painel: quantidade de alunos em prioridade Alta no último ano (207).

**Pergunta 1.** Em 2025, quantos alunos estão em prioridade Alta em cada fase, e que percentual dos alunos avaliados da fase isso representa?

| Fase | Alunos em prioridade Alta | Alunos avaliados | % em prioridade Alta |
|---|---|---|---|
| Alfa | 29 | 191 | 15,2 |
| Fase 1 | 36 | 146 | 24,7 |
| Fase 2 | 66 | 218 | 30,3 |
| Fase 3 | 28 | 117 | 23,9 |
| Fase 4 | 25 | 107 | 23,4 |
| Fase 5 | 18 | 177 | 10,2 |
| Fase 6 | 4 | 61 | 6,6 |
| Fase 7 | 1 | 44 | 2,3 |

*Leitura:* A Fase 2 concentra o maior número (66) e a maior proporção (30,3%). Das Fases 1 a 4, cerca de um em cada quatro alunos está em prioridade Alta. No ensino médio (Fases 5 a 7), fica entre 2% e 10%.

<details>
<summary>SQL que o Genie escreveu</summary>

```sql
SELECT fase_harmonizada_nome, COUNT(DISTINCT CASE WHEN prioridade_acompanhamento = '1. Alta' THEN id_aluno END) AS alunos_prioridade_alta, COUNT(DISTINCT id_aluno) AS alunos_avaliados, ROUND(try_divide(100.0 * COUNT(DISTINCT CASE WHEN prioridade_acompanhamento = '1. Alta' THEN id_aluno END),COUNT(DISTINCT id_aluno)), 1) AS pct_prioridade_alta FROM workspace.passos_gold.fato_aluno_ano WHERE ano = 2025 AND avaliado = TRUE AND fase_harmonizada_nome IS NOT NULL GROUP BY fase_harmonizada_nome, fase_harmonizada ORDER BY fase_harmonizada
```

</details>

**Pergunta 2.** Entre esses alunos de prioridade Alta de 2025, quais sinais de atenção aparecem mais?

| Sinal de atenção | Alunos |
|---|---|
| desempenho (IDA) abaixo de 5 | 174 |
| ponto de virada (IPV) abaixo de 6,5 | 161 |
| INDE caiu 0,5 ou mais | 127 |
| engajamento (IEG) abaixo de 7 | 126 |
| engajamento (IEG) entre 7 e 8 | 62 |
| defasagem de 2 fases ou mais | 23 |
| engajamento (IEG) entre 8 e 9 | 17 |

*Leitura:* O Genie abriu sozinho a coluna de texto com os sinais de cada aluno (explode + split). Desempenho baixo aparece em 174 dos 207 alunos, e IPV baixo em 161. Engajamento abaixo de 7 aparece em 126: é o sinal de maior peso na regra, mas não o mais frequente.

<details>
<summary>SQL que o Genie escreveu</summary>

```sql
SELECT sinal, COUNT(DISTINCT id_aluno) AS alunos FROM workspace.passos_gold.fato_aluno_ano LATERAL VIEW explode(split(sinais_de_atencao, ' · ')) s AS sinal WHERE ano = 2025 AND prioridade_acompanhamento = '1. Alta' GROUP BY sinal ORDER BY alunos DESC
```

</details>

**Pergunta 3.** Quantos desses alunos de prioridade Alta são novatos e quantos são veteranos?

| Tempo de casa | Alunos |
|---|---|
| Novato | 49 |
| Veterano | 158 |

*Leitura:* Três em cada quatro alunos de prioridade Alta já estavam no programa. O Genie manteve o contexto da conversa ("desses alunos") sem que a pergunta repetisse o ano.

<details>
<summary>SQL que o Genie escreveu</summary>

```sql
SELECT CASE WHEN ingressante_no_ano THEN 'Novato' ELSE 'Veterano' END AS tempo_de_casa, COUNT(DISTINCT id_aluno) AS alunos FROM workspace.passos_gold.fato_aluno_ano WHERE ano = 2025 AND prioridade_acompanhamento = '1. Alta' GROUP BY tempo_de_casa ORDER BY tempo_de_casa
```

</details>

**Hipótese.** O risco de 2025 não está nos recém-chegados. Está nas Fases 1 a 4 (155 dos 207 alunos), em quem já era aluno do programa (158) e tem desempenho baixo (174). Em 127 casos o INDE caiu 0,5 ponto ou mais em relação ao ano anterior.

**Recomendação.** Começar o acompanhamento pela Fase 2 (66 alunos) e priorizar reforço de desempenho, e não só resgate de engajamento. Para os 49 novatos, usar o acompanhamento de primeiro ano.

### B. Da queda do IDA à causa provável

**Ponto de partida.** Página 1 do painel: o IDA médio caiu de 6,35 em 2024 para 5,98 em 2025.

**Pergunta 1.** O IDA médio caiu de 2024 para 2025. Olhando só os alunos avaliados nos dois anos, qual foi a variação média do IDA em cada fase de origem?

| Fase de origem | Alunos nos dois anos | IDA médio 2024 | IDA médio 2025 | Variação média |
|---|---|---|---|---|
| Alfa | 148 | 7,52 | 6,36 | -1,17 |
| Fase 1 | 146 | 6,92 | 5,46 | -1,46 |
| Fase 2 | 135 | 6,44 | 5,73 | -0,71 |
| Fase 3 | 157 | 5,71 | 5,96 | 0,24 |
| Fase 4 | 75 | 6,42 | 6,85 | 0,43 |
| Fase 5 | 62 | 7,03 | 6,86 | -0,17 |
| Fase 6 | 11 | 7,21 | 6,29 | -0,92 |
| Fase 7 | 19 | 6,74 | 7,4 | 0,66 |

*Leitura:* A queda não é geral. Concentra-se em quem estava no Alfa (−1,17), na Fase 1 (−1,46) e na Fase 2 (−0,71). Nas Fases 3 e 4 o IDA subiu. O Genie foi direto à tabela de transições, que compara os mesmos alunos.

<details>
<summary>SQL que o Genie escreveu</summary>

```sql
SELECT fase_harmonizada_nome_origem AS fase_origem, COUNT(*) AS alunos_nos_dois_anos, ROUND(AVG(ida_origem), 2) AS ida_medio_2024, ROUND(AVG(ida_destino), 2) AS ida_medio_2025, ROUND(AVG(variacao_ida), 2) AS variacao_media_ida FROM workspace.passos_gold.fato_transicao_anual WHERE transicao = '2024 → 2025' AND ida_origem IS NOT NULL AND ida_destino IS NOT NULL GROUP BY fase_harmonizada_nome_origem ORDER BY fase_harmonizada_nome_origem
```

</details>

**Pergunta 2.** A variação do IDA foi diferente para quem avançou de fase e para quem continuou na mesma fase?

| Movimento de fase | Alunos nos dois anos | IDA médio 2024 | IDA médio 2025 | Variação média |
|---|---|---|---|---|
| Avançou de fase | 611 | 6,75 | 6,11 | -0,64 |
| Manteve fase | 142 | 6,27 | 6,08 | -0,2 |

*Leitura:* Quem avançou de fase perdeu 0,64 ponto. Quem ficou na mesma fase perdeu 0,20. A queda é três vezes maior para quem mudou de fase.

<details>
<summary>SQL que o Genie escreveu</summary>

```sql
SELECT CASE WHEN fases_avancadas > 0 THEN 'Avançou de fase' ELSE 'Manteve fase' END AS movimento_fase, COUNT(*) AS alunos_nos_dois_anos, ROUND(AVG(ida_origem), 2) AS ida_medio_2024, ROUND(AVG(ida_destino), 2) AS ida_medio_2025, ROUND(AVG(variacao_ida), 2) AS variacao_media_ida FROM workspace.passos_gold.fato_transicao_anual WHERE transicao = '2024 → 2025' AND ida_origem IS NOT NULL AND ida_destino IS NOT NULL GROUP BY CASE WHEN fases_avancadas > 0 THEN 'Avançou de fase' ELSE 'Manteve fase' END ORDER BY movimento_fase
```

</details>

**Pergunta 3.** E o engajamento (IEG) desses mesmos alunos, também caiu de 2024 para 2025?

| Alunos nos dois anos | IEG médio 2024 | IEG médio 2025 | Variação média |
|---|---|---|---|
| 753 | 8,45 | 8,67 | 0,22 |

*Leitura:* Não. O engajamento dos mesmos 753 alunos subiu de 8,45 para 8,67 (+0,22). Na 1ª rodada o Genie respondeu a mesma pergunta separando os dois grupos: +0,21 para quem avançou e +0,25 para quem ficou. As duas respostas são coerentes.

<details>
<summary>SQL que o Genie escreveu</summary>

```sql
SELECT COUNT(*) AS alunos_nos_dois_anos, ROUND(AVG(ieg_origem), 2) AS ieg_medio_2024, ROUND(AVG(ieg_destino), 2) AS ieg_medio_2025, ROUND(AVG(variacao_ieg), 2) AS variacao_media_ieg FROM workspace.passos_gold.fato_transicao_anual WHERE transicao = '2024 → 2025' AND ieg_origem IS NOT NULL AND ieg_destino IS NOT NULL
```

</details>

**Hipótese.** A queda do IDA em 2025 não vem de desinteresse: o engajamento subiu. Ela aparece na passagem de fase das séries iniciais, no ano em que as fases foram reorganizadas. A prova da fase seguinte é mais difícil, e o IDA compara o aluno com a exigência da fase em que ele está.

**Recomendação.** Reforçar a passagem do Alfa para as Fases 1 e 2, com nivelamento no início do ano, e acompanhar o IDA dessas turmas a cada bimestre. Antes de concluir que houve perda de aprendizado, comparar as provas de 2024 e 2025 dessas fases.

## 6. Limites observados

* O Genie responde com segurança mesmo quando erra. Na 1ª rodada ele afirmou que 100% dos alunos estavam em Topázio. Respostas com percentuais devem ser conferidas pelo SQL, que o agente sempre mostra.
* A mesma pergunta pode gerar SQL diferente a cada execução. Na exploração B, a terceira pergunta foi respondida por grupo na 1ª rodada e no total na 2ª. Os números eram coerentes, mas o nível de detalhe mudou.
* O agente descarta valores vazios ao agrupar. Categorias sem preenchimento precisam existir como valor explícito na camada de dados, como foi feito com o tipo de escola.
* O agente acrescenta colunas que não foram pedidas (quantidade de alunos, médias de origem e destino). Isso ajuda a leitura, mas uma comparação automática precisa aceitar colunas a mais.
* A validação cobre 15 perguntas. Perguntas fora dos padrões ensinados, principalmente as que pedem causa ou previsão, devem ser tratadas como hipótese a conferir.
* O Genie só enxerga a camada Gold. Não responde sobre nomes de alunos, professores ou dados que não estão no PEDE, como frequência diária ou motivo de saída.

## 7. SQL do Genie e SQL de referência na 2ª rodada

Para conferência, o SQL que o agente escreveu para cada pergunta, ao lado do SQL de referência.

**V01 · Qual foi o percentual de alunos em fase em cada ano, na régua comparável entre anos?** · Igual · 22,2 s

Todas as 2 coluna(s) da referência conferem.

<details>
<summary>SQL do Genie</summary>

```sql
SELECT ano, ROUND(100 * AVG(CASE WHEN nivel_defasagem_harmonizado = 'Em fase' THEN 1.0 ELSE 0.0 END), 1) AS pct_em_fase FROM workspace.passos_gold.fato_aluno_ano WHERE avaliado GROUP BY ano ORDER BY ano
```

</details>

<details>
<summary>SQL de referência</summary>

```sql
SELECT ano,
       ROUND(100 * AVG(CASE WHEN nivel_defasagem_harmonizado = 'Em fase' THEN 1.0 ELSE 0.0 END), 1) AS pct_em_fase
FROM workspace.passos_gold.fato_aluno_ano
WHERE avaliado
GROUP BY ano
ORDER BY ano
```

</details>

**V02 · Em 2025, quantos alunos há em cada nível de defasagem pela régua oficial do ano?** · Igual · 16,2 s

Todas as 2 coluna(s) da referência conferem.

<details>
<summary>SQL do Genie</summary>

```sql
SELECT nivel_defasagem, COUNT(DISTINCT id_aluno) AS alunos FROM workspace.passos_gold.fato_aluno_ano WHERE ano = 2025 AND avaliado AND nivel_defasagem IS NOT NULL GROUP BY nivel_defasagem ORDER BY nivel_defasagem
```

</details>

<details>
<summary>SQL de referência</summary>

```sql
SELECT nivel_defasagem,
       COUNT(DISTINCT id_aluno) AS alunos
FROM workspace.passos_gold.fato_aluno_ano
WHERE ano = 2025
GROUP BY nivel_defasagem
ORDER BY nivel_defasagem
```

</details>

**V03 · Considerando só os alunos avaliados em 2024 e também em 2025, qual foi a variação média do IDA?** · Igual · 16 s

Todas as 1 coluna(s) da referência conferem. O Genie trouxe 4 coluna(s) a mais.

<details>
<summary>SQL do Genie</summary>

```sql
SELECT transicao, COUNT(*) AS alunos_nos_dois_anos, ROUND(AVG(ida_origem), 2) AS ida_medio_no_primeiro_ano, ROUND(AVG(ida_destino), 2) AS ida_medio_no_segundo_ano, ROUND(AVG(variacao_ida), 2) AS variacao_media FROM workspace.passos_gold.fato_transicao_anual WHERE transicao = '2024 → 2025' GROUP BY transicao ORDER BY transicao
```

</details>

<details>
<summary>SQL de referência</summary>

```sql
SELECT ROUND(AVG(variacao_ida), 2) AS variacao_media_ida
FROM workspace.passos_gold.fato_transicao_anual
WHERE ano_origem = 2024 AND ano_destino = 2025
```

</details>

**V04 · Qual é o IDA médio em cada faixa de engajamento?** · Igual · 12,9 s

Todas as 2 coluna(s) da referência conferem.

<details>
<summary>SQL do Genie</summary>

```sql
SELECT `faixa_ieg`, ROUND(AVG(`ida`), 2) AS `ida_medio` FROM `workspace`.`passos_gold`.`fato_aluno_ano` WHERE `avaliado` GROUP BY `faixa_ieg` ORDER BY `faixa_ieg`
```

</details>

<details>
<summary>SQL de referência</summary>

```sql
SELECT faixa_ieg,
       ROUND(AVG(ida), 2) AS ida_medio
FROM workspace.passos_gold.fato_aluno_ano
WHERE avaliado
GROUP BY faixa_ieg
ORDER BY faixa_ieg
```

</details>

**V05 · Qual a correlação entre engajamento (IEG) e desempenho (IDA) em cada ano?** · Igual · 16 s

Todas as 2 coluna(s) da referência conferem.

<details>
<summary>SQL do Genie</summary>

```sql
SELECT ano, ROUND(CORR(ieg, ida), 2) AS correlacao_ieg_ida FROM workspace.passos_gold.fato_aluno_ano WHERE avaliado AND ieg IS NOT NULL AND ida IS NOT NULL GROUP BY ano ORDER BY ano
```

</details>

<details>
<summary>SQL de referência</summary>

```sql
SELECT ano,
       ROUND(CORR(ieg, ida), 2) AS correlacao_ieg_ida
FROM workspace.passos_gold.fato_aluno_ano
WHERE avaliado
GROUP BY ano
ORDER BY ano
```

</details>

**V06 · Em cada ano, que percentual dos alunos avaliados tem autoavaliação muito acima do desempenho?** · Igual · 12,9 s

Todas as 2 coluna(s) da referência conferem.

<details>
<summary>SQL do Genie</summary>

```sql
SELECT ano, ROUND(100.0 * AVG(CASE WHEN perfil_autoavaliacao = 'Percepção muito acima do desempenho' THEN 1.0 ELSE 0.0 END), 1) AS pct_muito_acima_do_desempenho FROM workspace.passos_gold.fato_aluno_ano WHERE avaliado GROUP BY ano ORDER BY ano
```

</details>

<details>
<summary>SQL de referência</summary>

```sql
SELECT ano,
       ROUND(100 * AVG(CASE WHEN perfil_autoavaliacao = 'Percepção muito acima do desempenho' THEN 1.0 ELSE 0.0 END), 1) AS pct_muito_acima
FROM workspace.passos_gold.fato_aluno_ano
WHERE avaliado
GROUP BY ano
ORDER BY ano
```

</details>

**V07 · Qual foi o IPS médio em cada ano?** · Igual · 12,8 s

Todas as 2 coluna(s) da referência conferem.

<details>
<summary>SQL do Genie</summary>

```sql
SELECT `ano`, ROUND(AVG(`ips`), 2) AS `ips_medio` FROM `workspace`.`passos_gold`.`fato_aluno_ano` WHERE `avaliado` GROUP BY `ano` ORDER BY `ano`
```

</details>

<details>
<summary>SQL de referência</summary>

```sql
SELECT ano,
       ROUND(AVG(ips), 2) AS ips_medio
FROM workspace.passos_gold.fato_aluno_ano
WHERE avaliado
GROUP BY ano
ORDER BY ano
```

</details>

**V08 · Em 2025, qual o IPP médio dos alunos em fase e dos alunos defasados, na régua comparável?** · Igual · 15,9 s

Todas as 2 coluna(s) da referência conferem.

<details>
<summary>SQL do Genie</summary>

```sql
SELECT CASE WHEN nivel_defasagem_harmonizado = 'Em fase' THEN 'Em fase' ELSE 'Defasado' END AS situacao, ROUND(AVG(ipp), 2) AS ipp_medio FROM workspace.passos_gold.fato_aluno_ano WHERE ano = 2025 AND avaliado = TRUE AND ipp IS NOT NULL GROUP BY situacao ORDER BY situacao
```

</details>

<details>
<summary>SQL de referência</summary>

```sql
SELECT CASE WHEN nivel_defasagem_harmonizado = 'Em fase' THEN 'Em fase' ELSE 'Defasado' END AS situacao,
       ROUND(AVG(ipp), 2) AS ipp_medio
FROM workspace.passos_gold.fato_aluno_ano
WHERE ano = 2025 AND avaliado
GROUP BY CASE WHEN nivel_defasagem_harmonizado = 'Em fase' THEN 'Em fase' ELSE 'Defasado' END
ORDER BY situacao
```

</details>

**V09 · Qual o percentual de alunos na Pedra Topázio em cada ano?** · Igual · 12,8 s

Todas as 2 coluna(s) da referência conferem.

<details>
<summary>SQL do Genie</summary>

```sql
SELECT `ano`, ROUND(100.0 * AVG(CASE WHEN `pedra` = 'Topázio' THEN 1.0 ELSE 0.0 END), 1) AS `pct_topazio` FROM `workspace`.`passos_gold`.`fato_aluno_ano` WHERE `avaliado` = TRUE GROUP BY `ano` ORDER BY `ano` ASC
```

</details>

<details>
<summary>SQL de referência</summary>

```sql
SELECT ano,
       ROUND(100 * AVG(CASE WHEN pedra = 'Topázio' THEN 1.0 ELSE 0.0 END), 1) AS pct_topazio
FROM workspace.passos_gold.fato_aluno_ano
WHERE avaliado
GROUP BY ano
ORDER BY ano
```

</details>

**V10 · Quantos alunos estão em cada prioridade de acompanhamento em 2025?** · Igual · 9,8 s

Todas as 2 coluna(s) da referência conferem.

<details>
<summary>SQL do Genie</summary>

```sql
SELECT prioridade_acompanhamento, COUNT(DISTINCT id_aluno) AS alunos FROM workspace.passos_gold.fato_aluno_ano WHERE ano = 2025 AND avaliado GROUP BY prioridade_acompanhamento ORDER BY prioridade_acompanhamento
```

</details>

<details>
<summary>SQL de referência</summary>

```sql
SELECT prioridade_acompanhamento,
       COUNT(DISTINCT id_aluno) AS alunos
FROM workspace.passos_gold.fato_aluno_ano
WHERE ano = 2025 AND avaliado
GROUP BY prioridade_acompanhamento
ORDER BY prioridade_acompanhamento
```

</details>

**V11 · Qual a taxa de permanência no ano seguinte para cada prioridade de acompanhamento?** · Igual · 9,7 s

Todas as 2 coluna(s) da referência conferem. O Genie trouxe 1 coluna(s) a mais.

<details>
<summary>SQL do Genie</summary>

```sql
SELECT prioridade_acompanhamento, COUNT(DISTINCT id_aluno) AS alunos, ROUND(100 * AVG(CASE WHEN presente_no_ano_seguinte THEN 1.0 ELSE 0.0 END), 1) AS taxa_permanencia FROM workspace.passos_gold.fato_aluno_ano WHERE avaliado AND fase_harmonizada <= 6 AND presente_no_ano_seguinte IS NOT NULL GROUP BY prioridade_acompanhamento ORDER BY prioridade_acompanhamento
```

</details>

<details>
<summary>SQL de referência</summary>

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

</details>

**V12 · De 2024 para 2025, quantos alunos subiram, mantiveram ou caíram de Pedra?** · Igual · 12,8 s

Todas as 2 coluna(s) da referência conferem.

<details>
<summary>SQL do Genie</summary>

```sql
SELECT movimento_pedra, COUNT(DISTINCT id_aluno) AS alunos FROM workspace.passos_gold.fato_transicao_anual WHERE transicao = '2024 → 2025' AND movimento_pedra IS NOT NULL GROUP BY movimento_pedra ORDER BY movimento_pedra
```

</details>

<details>
<summary>SQL de referência</summary>

```sql
SELECT movimento_pedra,
       COUNT(*) AS alunos
FROM workspace.passos_gold.fato_transicao_anual
WHERE ano_origem = 2024 AND ano_destino = 2025
GROUP BY movimento_pedra
ORDER BY movimento_pedra
```

</details>

**V13 · Qual a taxa de permanência no ano seguinte por Pedra?** · Igual · 16,7 s

Todas as 2 coluna(s) da referência conferem. O Genie trouxe 1 coluna(s) a mais.

<details>
<summary>SQL do Genie</summary>

```sql
SELECT pedra, COUNT(DISTINCT id_aluno) AS alunos, ROUND(100 * AVG(CASE WHEN presente_no_ano_seguinte THEN 1.0 ELSE 0.0 END), 1) AS taxa_permanencia FROM workspace.passos_gold.fato_aluno_ano WHERE avaliado AND fase_harmonizada <= 6 AND presente_no_ano_seguinte IS NOT NULL GROUP BY pedra, pedra_ordem ORDER BY pedra_ordem
```

</details>

<details>
<summary>SQL de referência</summary>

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

</details>

**V14 · Em 2025, qual o INDE médio por tipo de escola?** · Igual · 12,9 s

Todas as 2 coluna(s) da referência conferem.

<details>
<summary>SQL do Genie</summary>

```sql
SELECT `tipo_instituicao`, ROUND(AVG(`inde`), 2) AS `inde_medio` FROM `workspace`.`passos_gold`.`fato_aluno_ano` WHERE `ano` = 2025 AND `avaliado` = TRUE AND `tipo_instituicao` IS NOT NULL GROUP BY `tipo_instituicao` ORDER BY `tipo_instituicao`
```

</details>

<details>
<summary>SQL de referência</summary>

```sql
SELECT tipo_instituicao,
       ROUND(AVG(inde), 2) AS inde_medio
FROM workspace.passos_gold.fato_aluno_ano
WHERE ano = 2025 AND avaliado
GROUP BY tipo_instituicao
ORDER BY inde_medio DESC
```

</details>

**V15 · Quantos alunos novatos de 2024 não voltaram em 2025?** · Igual · 12,9 s

Todas as 1 coluna(s) da referência conferem.

<details>
<summary>SQL do Genie</summary>

```sql
SELECT COUNT(DISTINCT `id_aluno`) AS `novatos_que_nao_voltaram` FROM `workspace`.`passos_gold`.`fato_aluno_ano` WHERE `ano` = 2024 AND `ingressante_no_ano` = TRUE AND `presente_no_ano_seguinte` = FALSE AND `presente_no_ano_seguinte` IS NOT NULL
```

</details>

<details>
<summary>SQL de referência</summary>

```sql
SELECT COUNT(DISTINCT id_aluno) AS novatos_que_nao_voltaram
FROM workspace.passos_gold.fato_aluno_ano
WHERE ano = 2024
  AND avaliado
  AND ingressante_no_ano
  AND fase_harmonizada <= 6
  AND presente_no_ano_seguinte = false
```

</details>

## 8. Como repetir

* Rode o notebook `10_validacao_genie`. Ele cria uma nova rodada e mostra os vereditos e as divergências.
* Consulte o histórico: `SELECT rodada, codigo, veredito, detalhe_comparacao, sql_genie FROM workspace.passos_gold.genie_validacao ORDER BY rodada, codigo`.
* As mesmas perguntas estão na aba **Benchmarks** do agente, para rodar a avaliação pela interface do Genie.

Registro extraído das tabelas workspace.passos_gold.genie_validacao e workspace.passos_gold.genie_exploracao, gravadas pelo notebook 10_validacao_genie. As tabelas guardam também a resposta em texto e o resultado completo de cada pergunta.
