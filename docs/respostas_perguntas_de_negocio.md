# Respostas às 11 perguntas de negócio

> Documento gerado por `tests/gerar_documentacao.py`. Não edite à mão: altere o notebook de origem e gere de novo.

Este documento reúne, para cada pergunta do enunciado, o resultado das consultas do notebook `06_respostas_perguntas_negocio` e a leitura de cada resultado. As tabelas vêm da execução local do pipeline (`tests/run_local.py`), que roda os mesmos arquivos de notebook; no Databricks os números são os mesmos. O SQL de cada consulta está no notebook.

## 1. Adequação do nível educacional (IAN)
*Qual é o perfil de defasagem e como evolui ao longo dos anos e das fases? Quantos alunos em cada nível? Há grupos prioritários?*

### 1a. Perfil de defasagem por ano, entre os alunos avaliados: régua oficial de cada ano e régua harmonizada (comparável)

| ano | alunos_avaliados | em_fase | moderada | severa | pct_em_fase_oficial | pct_severa_oficial | pct_em_fase_harmonizado | ian_medio |
|---|---|---|---|---|---|---|---|---|
| 2022 | 860 | 259 | 573 | 28 | 30,1 | 3,3 | 30,1 | 6,42 |
| 2023 | 931 | 387 | 531 | 13 | 41,6 | 1,4 | 41,6 | 7,04 |
| 2024 | 1054 | 520 | 531 | 3 | 49,3 | 0,3 | 49,3 | 7,46 |
| 2025 | 1061 | 444 | 543 | 74 | 41,8 | 7 | 66,5 | 6,92 |

**Leitura.** Pela régua oficial de cada ano, a parcela de alunos avaliados em fase subiu de 30,1% (2022) para 41,6% (2023) e 49,3% (2024), e a defasagem severa caiu de 28 para 3 alunos. Em 2025 a série se quebra: 41,8% em fase e 74 alunos em defasagem severa. Antes de ler isso como piora, é preciso considerar que 2025 é o ano em que as fases foram redesenhadas. A última coluna mostra o mesmo ano pela régua anterior: 66,5% em fase.

### 1b. A queda de 2025 é real ou é efeito da nova régua? Mesmos alunos, 2024 e 2025

| alunos_nos_dois_anos | pct_em_fase_2024 | pct_em_fase_2025_regua_oficial | pct_em_fase_2025_regua_anterior | variacao_media_defasagem_oficial | variacao_media_defasagem_harmonizada |
|---|---|---|---|---|---|
| 753 | 53,9 | 38,8 | 67,2 | -0,5 | 0,33 |

**Leitura.** Os mesmos 753 alunos tinham 53,9% em fase em 2024. Em 2025 seriam 38,8% pela régua nova e 67,2% pela régua anterior. **A queda de 2025 é efeito da mudança de método, não dos alunos.** A estrutura nova tem uma fase por ano escolar. Na anterior, uma fase cobria dois anos escolares, e um aluno até um ano atrás ainda contava como "em fase".

*Limite:* a régua harmonizada é uma estimativa nossa, construída com a tabela oficial de correspondência de fases. Ela serve para comparar anos, não para substituir o IAN oficial de 2025.

### 1c. Os mesmos alunos recuperam atraso de um ano para o outro? Variação média da defasagem harmonizada

| transicao | alunos | pct_em_fase_origem | pct_em_fase_destino | variacao_media_defasagem |
|---|---|---|---|---|
| 2022 → 2023 | 570 | 31,6 | 36,5 | 0,12 |
| 2023 → 2024 | 678 | 43,7 | 55 | 0,27 |
| 2024 → 2025 | 753 | 53,9 | 67,2 | 0,33 |

**Leitura.** Nas três transições, os mesmos alunos recuperam atraso em relação à idade: +0,12 fase (2022 → 2023), +0,27 (2023 → 2024) e +0,33 (2024 → 2025). É a evidência mais consistente de evolução em toda a base, porque acompanha as mesmas pessoas e usa uma única régua.

### 1d. Defasagem por fase (escala harmonizada, alunos avaliados): % em fase em cada ano

| fase_harmonizada | fase_harmonizada_nome | pct_em_fase_2022 | pct_em_fase_2023 | pct_em_fase_2024 | pct_em_fase_2025 | alunos_2025 |
|---|---|---|---|---|---|---|
| 0 | Alfa | 36 | 49 | 25 | 35 | 191 |
| 1 | Fase 1 | 16 | 24 | 29 | 51 | 146 |
| 2 | Fase 2 | 28 | 38 | 63 | 73 | 218 |
| 3 | Fase 3 | 45 | 52 | 74 | 91 | 117 |
| 4 | Fase 4 | 34 | 55 | 44 | 81 | 107 |
| 5 | Fase 5 | 27 | 37 | 44 | 76 | 177 |
| 6 | Fase 6 | 17 | 27 | 52 | 57 | 61 |
| 7 | Fase 7 | 24 | 60 | 100 | 100 | 44 |

**Leitura.** A melhora aparece em quase todas as fases. Em 2025, a defasagem se concentra nas fases de entrada: 35% em fase no Alfa e 51% na Fase 1, contra 73% a 91% nas Fases 2 a 5. Quem chega ao programa já chega atrasado, e o atraso diminui com a permanência.

### 1e. Grupos prioritários: % em fase (régua harmonizada, alunos avaliados) por tipo de escola, gênero e novato x veterano

| recorte | grupo | alunos_ano | pct_em_fase | pct_defasagem_2_fases_ou_mais |
|---|---|---|---|---|
| Gênero | Feminino | 2089 | 49,9 | 10,7 |
| Gênero | Masculino | 1817 | 45,6 | 13,8 |
| Tempo de casa | Novato no ano | 1396 | 45,1 | 11,3 |
| Tempo de casa | Veterano | 2510 | 49,5 | 12,6 |
| Tipo de escola | Privada | 75 | 61,3 | 9,3 |
| Tipo de escola | Privada com bolsa ou parceria | 441 | 77,1 | 5 |
| Tipo de escola | Pública | 3372 | 44 | 13 |

**Leitura — grupos prioritários.**

* **Escola pública:** 44,0% em fase, contra 77,1% dos alunos de escola privada com bolsa ou parceria. São 13,0% com atraso de duas fases ou mais, contra 5,0%. É a maior diferença entre grupos.
* **Meninos:** 45,6% em fase, contra 49,9% das meninas, e mais atraso de duas fases ou mais (13,8% contra 10,7%).
* **Novatos:** 45,1% em fase, contra 49,5% dos veteranos.

### 1f. Onde estão os alunos com defasagem severa em 2025 (régua oficial de 2025)

| fase_2025 | alunos | defasagem_severa | pct_severa | inde_medio_dos_severos | inde_medio_da_fase |
|---|---|---|---|---|---|
| 0 | 73 | 1 | 1,4 | 8,08 | 7,43 |
| 1 | 118 | 7 | 5,9 | 6,42 | 7,61 |
| 2 | 146 | 11 | 7,5 | 5,17 | 7,09 |
| 3 | 218 | 10 | 4,6 | 5,91 | 7,05 |
| 4 | 117 | 10 | 8,5 | 6,05 | 7,14 |
| 5 | 107 | 20 | 18,7 | 6,41 | 7 |
| 6 | 107 | 8 | 7,5 | 6,1 | 7,7 |
| 7 | 70 | 7 | 10 | 7,19 | 7,95 |
| 8 | 29 | 0 | 0 |  | 7,98 |
| 9 | 32 | 0 | 0 |  | 8,4 |
| 10 | 14 | 0 | 0 |  | 8,21 |
| 11 | 30 | 0 | 0 |  | 7,86 |

**Leitura.** Pela régua oficial de 2025, são 74 alunos em defasagem severa. A Fase 5 (7º ano) concentra 20 deles: quase 1 em cada 5 alunos da fase. Esses alunos também têm INDE bem abaixo da média da fase (por exemplo, 6,41 contra 7,00 na Fase 5 e 5,17 contra 7,09 na Fase 2). **Recomendação:** tratar os 74 como lista nominal de acompanhamento, começando pela Fase 5.

## 2. Desempenho acadêmico (IDA)
*O desempenho está melhorando, estagnado ou caindo? Onde estão as mudanças mais relevantes? Como separar tendência de oscilação?*

### 2a. IDA e notas por ano (todos os avaliados): a fotografia de cada ano

| ano | alunos_avaliados | ida_medio | ida_mediano | matematica | portugues | ingles | pct_ida_abaixo_de_5 |
|---|---|---|---|---|---|---|---|
| 2022 | 860 | 6,09 | 6,3 | 5,81 | 6,32 | 5,88 | 27,3 |
| 2023 | 931 | 6,67 | 6,8 | 6,41 | 6,82 | 6,21 | 14,5 |
| 2024 | 1054 | 6,35 | 6,75 | 6,23 | 6,17 | 6,59 | 25 |
| 2025 | 1061 | 5,98 | 6,15 | 5,67 | 6,08 | 6,35 | 27,9 |

**Leitura.** A fotografia de cada ano mostra o IDA subindo de 6,09 para 6,67 e depois caindo para 6,35 e 5,98. A parcela com IDA abaixo de 5 foi de 27,3% (2022) a 14,5% (2023) e voltou a 27,9% (2025). Em 2025, Matemática é a nota mais baixa (5,67). Mas a fotografia mistura alunos diferentes a cada ano. A consulta seguinte acompanha os mesmos alunos.

### 2b. Mesmos alunos: variação do IDA de um ano para o outro, com margem de erro (intervalo de 95%)

| transicao | alunos | ida_origem | ida_destino | variacao_media_ida | margem_de_erro | leitura | pct_caiu_1_ponto_ou_mais | pct_subiu_1_ponto_ou_mais |
|---|---|---|---|---|---|---|---|---|
| 2022 → 2023 | 570 | 6,5 | 6,61 | 0,11 | 0,13 | Dentro da margem de erro | 24,6 | 26,5 |
| 2023 → 2024 | 678 | 6,82 | 6,34 | -0,48 | 0,14 | Mudança real (fora da margem) | 36,3 | 20,6 |
| 2024 → 2025 | 753 | 6,66 | 6,1 | -0,56 | 0,13 | Mudança real (fora da margem) | 42,9 | 18,6 |

**Leitura — resposta à pergunta.** Entre os alunos que permanecem, o IDA **não está melhorando**:

* 2022 → 2023: +0,11, dentro da margem de erro (±0,13). Não dá para afirmar que mudou.
* 2023 → 2024: -0,48, fora da margem.
* 2024 → 2025: -0,56, fora da margem. 42,9% dos alunos perderam 1 ponto ou mais e 18,6% ganharam.

São duas quedas seguidas, e as duas superam a margem de erro.

### 2c. A mudança aparece em todas as fases ou só em algumas? Variação do IDA por fase de origem e transição

| fase_harmonizada_origem | fase_harmonizada_nome_origem | var_ida_2022_2023 | var_ida_2023_2024 | var_ida_2024_2025 | alunos_2024_2025 |
|---|---|---|---|---|---|
| 0 | Alfa | -0,15 | -0,75 | -1,17 | 148 |
| 1 | Fase 1 | 0,19 | -0,11 | -1,46 | 146 |
| 2 | Fase 2 | 0,38 | -1,38 | -0,71 | 135 |
| 3 | Fase 3 | 0,45 | -0,14 | 0,24 | 157 |
| 4 | Fase 4 | -0,62 | 0,31 | 0,43 | 75 |
| 5 | Fase 5 | 0,3 | 0,51 | -0,17 | 62 |
| 6 | Fase 6 | 0,18 | 0,17 | -0,92 | 11 |
| 7 | Fase 7 | -0,2 |  | 0,66 | 19 |

**Leitura.** A queda não é uniforme. Em 2024 → 2025 ela se concentra nas fases iniciais: Alfa (-1,17), Fase 1 (-1,46) e Fase 2 (-0,71). As Fases 3 e 4 subiram (+0,24 e +0,43). Em 2023 → 2024 a maior queda foi na Fase 2 (-1,38). As fases iniciais são justamente as que foram desdobradas na reestruturação de 2025.

### 2d. IDA por etapa de ensino e ano (todos os avaliados)

| etapa_ensino | ida_2022 | ida_2023 | ida_2024 | ida_2025 |
|---|---|---|---|---|
| 1. Alfa a Fase 2 (até o 6º ano) | 6,4 | 7,02 | 6,8 | 5,84 |
| 2. Fases 3 e 4 (7º ao 9º ano) | 5,45 | 5,86 | 5,54 | 5,45 |
| 3. Fases 5 a 7 (ensino médio) | 5,89 | 6,36 | 6,43 | 6,67 |

**Leitura.** Por etapa, só o ensino médio (Fases 5 a 7) tem alta em todos os anos: 5,89 → 6,36 → 6,43 → 6,67. As Fases 3 e 4 estão no patamar mais baixo e estável (5,45 em 2022 e em 2025). As fases iniciais caíram de 6,80 para 5,84 no último ano.

### 2e. Quem avançou de fase teve queda maior? (a prova da fase seguinte é mais difícil)

| transicao | avanco | alunos | variacao_media_ida | variacao_media_ieg |
|---|---|---|---|---|
| 2022 → 2023 | 1. Ficou na mesma fase | 196 | 0,84 | 0,23 |
| 2022 → 2023 | 2. Avançou 1 fase | 368 | -0,25 | 0,22 |
| 2022 → 2023 | 3. Avançou 2 fases ou mais | 6 | -1,25 | 0,32 |
| 2023 → 2024 | 1. Ficou na mesma fase | 181 | 0,26 | -0,57 |
| 2023 → 2024 | 2. Avançou 1 fase | 479 | -0,71 | -0,86 |
| 2023 → 2024 | 3. Avançou 2 fases ou mais | 18 | -1,75 | -1,75 |
| 2024 → 2025 | 1. Ficou na mesma fase | 142 | -0,2 | 0,25 |
| 2024 → 2025 | 2. Avançou 1 fase | 483 | -0,67 | 0,19 |
| 2024 → 2025 | 3. Avançou 2 fases ou mais | 128 | -0,53 | 0,26 |

**Leitura — o limite do IDA.** Quem ficou na mesma fase ganhou nota (+0,84 e +0,26) ou perdeu pouco (-0,20). Quem avançou uma fase perdeu nota nas três transições (-0,25, -0,71 e -0,67). A prova fica mais difícil a cada fase, então parte da "queda" é o aluno sendo medido por uma régua mais exigente. **O IDA compara alunos dentro da mesma fase; não mede aprendizado acumulado entre fases.**

**Como separar tendência de oscilação.** Usamos cinco testes. Uma mudança só é tratada como tendência quando passa em todos:

| Teste | Queda do IDA 2023 → 2024 | Queda do IDA 2024 → 2025 |
|---|---|---|
| 1. Vale para os mesmos alunos? | Sim | Sim |
| 2. Supera a margem de erro? | Sim | Sim |
| 3. Repete-se em dois ciclos? | Sim | Sim |
| 4. É generalizada entre as fases? | Não: cai em 4 de 7 fases | Não: cai em 5 de 8 fases |
| 5. Não coincide com mudança de instrumento? | Sim | **Não** (reestruturação das fases) |

Conclusão: a queda é real nas fases iniciais (Alfa, 1 e 2), não no programa todo, e merece ação ali. A leitura de 2025 precisa de cautela, porque coincide com a mudança de fases.

## 3. Engajamento (IEG)
*Como o engajamento se relaciona com o desempenho (IDA) e com o ponto de virada (IPV)? Há padrões de engajamento associados a resultados melhores?*

### 3a. Correlação do IEG com IDA e IPV em cada ano (1 = andam juntos, 0 = sem relação)

| ano | alunos | ieg_medio | correlacao_ieg_ida | correlacao_ieg_ipv |
|---|---|---|---|---|
| 2022 | 860 | 7,89 | 0,56 | 0,59 |
| 2023 | 931 | 8,7 | 0,46 | 0,45 |
| 2024 | 1054 | 8,09 | 0,55 | 0,54 |
| 2025 | 1061 | 8,61 | 0,61 | 0,58 |

**Leitura.** Engajamento e desempenho andam juntos em todos os anos: a correlação entre IEG e IDA fica entre 0,46 e 0,61, e entre IEG e IPV, entre 0,45 e 0,59.

### 3b. Resultados por faixa de engajamento (todos os anos)

| faixa_ieg | alunos_ano | ida_medio | ipv_medio | inde_medio | pct_quartzo | pct_topazio | pct_permaneceu_no_ano_seguinte |
|---|---|---|---|---|---|---|---|
| 1. Abaixo de 7 | 652 | 4,45 | 6,35 | 5,97 | 49,2 | 0 | 45,4 |
| 2. De 7 a 8 | 586 | 5,6 | 7,07 | 6,83 | 12,1 | 4,1 | 65,9 |
| 3. De 8 a 9 | 919 | 6,32 | 7,47 | 7,28 | 4,2 | 15,1 | 74,6 |
| 4. De 9 a 10 | 1749 | 7,14 | 8,11 | 7,97 | 0,6 | 49,4 | 85,2 |

**Leitura.** O padrão é uma escada. Da faixa mais baixa de engajamento para a mais alta:

* o IDA médio sobe de 4,45 para 7,14 e o IPV, de 6,35 para 8,11;
* a parcela em Quartzo cai de 49,2% para 0,6% e a de Topázio sobe de 0% para 49,4%;
* a permanência no ano seguinte sobe de 45,4% para 85,2%.

*Limite:* o IEG entra no INDE com peso de 20%, então parte da relação com a Pedra é mecânica. IDA e IPV são medidos à parte, mas o IPV é dado por um conselho que conhece o engajamento do aluno.

### 3c. O engajamento de um ano antecipa o resultado do ano seguinte? (mesmos alunos)

| faixa_ieg_no_ano_de_origem | alunos | ida_no_ano_seguinte | ipv_no_ano_seguinte | pct_quartzo_no_ano_seguinte | pct_topazio_no_ano_seguinte |
|---|---|---|---|---|---|
| 1. Abaixo de 7 | 225 | 5,24 | 6,62 | 33,8 | 4 |
| 2. De 7 a 8 | 295 | 5,62 | 7,01 | 18,6 | 10,2 |
| 3. De 8 a 9 | 511 | 6,19 | 7,43 | 11,7 | 20,7 |
| 4. De 9 a 10 | 970 | 6,87 | 7,97 | 3,6 | 47,3 |

**Leitura.** O engajamento de um ano antecipa o resultado do seguinte. Dos alunos com IEG abaixo de 7, 33,8% estavam em Quartzo no ano seguinte e 4,0% em Topázio. Dos que tinham IEG de 9 a 10, 3,6% estavam em Quartzo e 47,3% em Topázio.

### 3d. Quando o engajamento do aluno muda, o desempenho muda junto?

| mudanca_no_engajamento | alunos | variacao_media_ida | variacao_media_ipv | variacao_media_inde |
|---|---|---|---|---|
| 1. IEG caiu 1 ponto ou mais | 382 | -1,27 | -0,96 | -0,76 |
| 2. IEG estável | 1309 | -0,25 | -0,03 | -0,04 |
| 3. IEG subiu 1 ponto ou mais | 310 | 0,44 | 0,35 | 0,44 |

**Leitura.** Quando o engajamento do aluno cai 1 ponto ou mais, o IDA cai em média 1,27 e o IPV, 0,96. Quando sobe 1 ponto ou mais, o IDA sobe 0,44 e o IPV, 0,35. A relação aparece no nível e na variação, o que a torna o sinal mais útil para acompanhamento. Associação não prova causa: um aluno pode se desengajar por causa de notas ruins, e não o contrário.

## 4. Autoavaliação (IAA)
*A percepção dos alunos sobre si mesmos é coerente com o desempenho e o engajamento? Que diferenças merecem investigação?*

### 4a. Autoavaliação por ano, só de quem respondeu, e relação com desempenho e engajamento

| ano | responderam | nao_responderam | iaa_medio | pct_iaa_9_ou_mais | correlacao_iaa_ida | correlacao_iaa_ieg |
|---|---|---|---|---|---|---|
| 2022 | 821 | 39 | 8,67 | 50,5 | 0,15 | 0,18 |
| 2023 | 745 | 186 | 8,63 | 51 | 0,11 | 0,12 |
| 2024 | 1034 | 20 | 8,71 | 48,4 | 0,15 | 0,19 |
| 2025 | 1051 | 10 | 8,73 | 50,9 | 0,12 | 0,17 |

**Leitura.** A autoavaliação é alta e quase não muda: média de 8,6 a 8,7 em todos os anos, com cerca de metade dos alunos com nota 9 ou mais. A correlação com o desempenho (0,11 a 0,15) e com o engajamento (0,12 a 0,19) é fraca. **A percepção dos alunos não acompanha o resultado.**

### 4b. A autoavaliação acompanha a nota? IAA médio por faixa de desempenho

| faixa_de_desempenho | alunos_ano | ida_medio | iaa_medio | diferenca_media_iaa_menos_ida |
|---|---|---|---|---|
| 1. IDA abaixo de 4 | 459 | 2,82 | 8,53 | 5,71 |
| 2. IDA de 4 a 6 | 968 | 5,05 | 8,58 | 3,53 |
| 3. IDA de 6 a 8 | 1449 | 6,97 | 8,69 | 1,72 |
| 4. IDA de 8 a 10 | 775 | 8,67 | 8,93 | 0,26 |

**Leitura.** Alunos com IDA abaixo de 4 se avaliam com 8,53, e alunos com IDA de 8 a 10, com 8,93. A nota muda 5,9 pontos entre os grupos e a autoavaliação, 0,4. A distância entre percepção e desempenho vai de 5,71 pontos no grupo de menor nota a 0,26 no de maior.

### 4c. Perfis de percepção x desempenho

| perfil_autoavaliacao | alunos_ano | pct | iaa_medio | ida_medio | ieg_medio | inde_medio |
|---|---|---|---|---|---|---|
| Percepção próxima do desempenho | 2219 | 56,8 | 8,59 | 7,29 | 8,77 | 7,76 |
| Percepção muito acima do desempenho | 1320 | 33,8 | 9 | 4,43 | 7,67 | 6,69 |
| Autoavaliação não respondida | 255 | 6,5 |  | 5,85 | 7,73 | 6,16 |
| Percepção abaixo do desempenho | 112 | 2,9 | 6,95 | 8,66 | 8,96 | 8,03 |

**Leitura — diferenças que merecem investigação.**

* **Percepção muito acima do desempenho (33,8%):** IAA de 9,00 com IDA de 4,43 e o menor engajamento (7,67). O aluno não percebe a própria dificuldade, ou o questionário mede bem-estar e não percepção de aprendizado.
* **Percepção abaixo do desempenho (2,9%, 112 casos):** IDA de 8,66 e engajamento alto com IAA de 6,95. São bons alunos que não se sentem bem, o que vale uma conversa com a psicologia.
* **Não responderam (6,5%):** têm o INDE mais baixo (6,16), em parte pelo motivo mostrado na consulta seguinte.

### 4d. Quanto custa não responder a autoavaliação? Alunos de 2023 que não responderam:

| alunos_que_nao_responderam | inde_oficial_medio | inde_simulado_medio | quartzo_oficial | quartzo_simulado | topazio_oficial | topazio_simulado | mudariam_de_pedra |
|---|---|---|---|---|---|---|---|
| 186 | 6,47 | 7,33 | 51 | 11 | 1 | 39 | 155 |

**Leitura.** Em 2023, 186 alunos avaliados não responderam a autoavaliação, e o INDE contou zero. Isso tira em média 0,86 ponto do INDE de cada um. Com o IAA médio de quem respondeu, o grupo teria 11 alunos em Quartzo em vez de 51 e 39 em Topázio em vez de 1. **155 dos 186 mudariam de Pedra.**

**Recomendação:** tratar questionário não respondido como dado ausente (recalcular o INDE com os pesos dos demais indicadores) ou cobrar a resposta antes do fechamento. Custo baixo, efeito direto na classificação.

## 5. Aspectos psicossociais (IPS)
*Há padrões psicossociais associados a mudanças no desempenho ou no engajamento? O que merece atenção, dados os limites da base?*

### 5a. IPS por ano: 2023 destoa dos demais (sinal de mudança de instrumento, não de mudança dos alunos)

| ano | alunos_com_ips | ips_medio | ips_mediano | ips_minimo | ips_maximo | valores_distintos |
|---|---|---|---|---|---|---|
| 2022 | 860 | 6,91 | 7,5 | 2,5 | 10 | 12 |
| 2023 | 931 | 5,13 | 5 | 2,52 | 10 | 21 |
| 2024 | 1054 | 6,83 | 7,51 | 2,51 | 10 | 24 |
| 2025 | 1061 | 6,77 | 7,5 | 2,5 | 10 | 21 |

**Leitura.** O IPS de 2023 destoa: média de 5,13 e mediana de 5,0, contra médias de 6,8 a 6,9 e mediana de 7,5 nos outros três anos. Uma diferença desse tamanho, só em um ano e com retorno ao patamar anterior, indica mudança de instrumento ou de critério. **Comparar o IPS de 2023 com o de outros anos em valor absoluto leva a conclusões erradas.**

### 5b. Nível: alunos com IPS mais baixo têm resultados piores? (2022, 2024 e 2025; 2023 fica fora pela mudança de escala)

| faixa_ips | alunos_ano | ida_medio | ieg_medio | ipv_medio | pct_quartzo |
|---|---|---|---|---|---|
| 1. IPS até 5 | 464 | 5,6 | 7,87 | 6,68 | 30,2 |
| 2. IPS de 5 a 6,5 | 547 | 6,14 | 8,22 | 7,31 | 13,2 |
| 3. IPS de 6,5 a 7,5 | 990 | 6,08 | 8,19 | 7,39 | 11 |
| 4. IPS acima de 7,5 | 974 | 6,47 | 8,41 | 7,64 | 4,9 |

**Leitura.** No nível, o IPS separa grupos: 30,2% dos alunos com IPS até 5 estão em Quartzo, contra 4,9% dos que têm IPS acima de 7,5. O IDA vai de 5,60 a 6,47 entre as faixas. *Limite:* o IPS entra no INDE com peso de 10%, o que explica parte da relação com a Pedra.

### 5c. Mudança: o IPS de um ano antecipa a variação de desempenho ou de engajamento no ano seguinte?

| transicao | alunos | corr_ips_origem_x_variacao_ida | corr_ips_origem_x_variacao_ieg | corr_variacao_ips_x_variacao_ida | corr_variacao_ips_x_variacao_ieg |
|---|---|---|---|---|---|
| 2022 → 2023 | 570 | 0,06 | -0,01 | 0,03 | 0,05 |
| 2023 → 2024 | 678 | 0,05 | 0,06 | 0 | 0 |
| 2024 → 2025 | 753 | 0,03 | -0,08 | 0,08 | 0,14 |

**Leitura — resposta à pergunta.** O IPS **não antecipa mudanças**. A correlação entre o IPS de um ano e a variação de IDA ou de IEG no ano seguinte fica entre -0,08 e 0,06, praticamente zero. A variação do próprio IPS também não acompanha a variação de desempenho (0,00 a 0,08) e acompanha pouco a de engajamento (até 0,14).

### 5d. Recomendação da psicologia em 2022 e o que aconteceu com o aluno em 2023

| recomendacao_psicologia | alunos_2022 | ips_medio | inde_medio_2022 | pct_permaneceu_em_2023 | variacao_ida_de_quem_ficou | variacao_ieg_de_quem_ficou |
|---|---|---|---|---|---|---|
| Não atendido | 406 | 7,5 | 7,11 | 66,5 | 0,14 | 0,32 |
| Sem limitações | 254 | 7,07 | 7,22 | 73,6 | 0,12 | 0 |
| Requer avaliação | 158 | 5,53 | 6,71 | 72,2 | 0,21 | 0,33 |
| Não indicado | 37 | 5,09 | 6,29 | 64,9 | -0,48 | 0,23 |
| Não avaliado | 5 | 7,5 | 7,64 | 100 | -0,94 | 1,04 |

**Leitura.** Os alunos que a psicologia marcou como "Requer avaliação" em 2022 (158) tinham INDE mais baixo (6,71 contra 7,22 dos "Sem limitações"), mas permaneceram na mesma proporção (72,2% contra 73,6%) e evoluíram de forma parecida. O grupo "Não indicado" (37 alunos) é o que mais preocupa: menor INDE (6,29), menor permanência (64,9%) e queda de IDA (-0,48).

**O que merece atenção da equipe pedagógica**

1. Alunos com IPS até 5: três em cada dez estão em Quartzo.
2. Bons alunos que se avaliam mal (pergunta 4): sinal psicossocial que o IPS não captura.
3. Registrar a recomendação da psicologia todos os anos. Ela só existe em 2022, e por isso não é possível medir o efeito do atendimento.

*Limites:* escala com poucos valores possíveis, quebra de série em 2023 e ausência de dados sobre o atendimento prestado.

## 6. Aspectos psicopedagógicos (IPP)
*As avaliações psicopedagógicas reforçam ou divergem da defasagem medida pelo IAN? Que situações pedem análise mais profunda?*

### 6a. IPP médio por nível de defasagem (2023 a 2025, anos em que o IPP existe)

| ano | nivel_defasagem | alunos | ipp_medio | ipp_mediano |
|---|---|---|---|---|
| 2023 | Em fase | 387 | 7,66 | 7,81 |
| 2023 | Moderada | 531 | 7,51 | 7,5 |
| 2023 | Severa | 13 | 6,88 | 7,5 |
| 2024 | Em fase | 520 | 7,69 | 7,71 |
| 2024 | Moderada | 531 | 7,41 | 7,5 |
| 2024 | Severa | 3 | 7,26 | 7,03 |
| 2025 | Em fase | 444 | 7,95 | 8 |
| 2025 | Moderada | 543 | 7,51 | 7,5 |
| 2025 | Severa | 74 | 6,83 | 7,05 |

**Leitura.** O IPP acompanha a defasagem na direção esperada, mas com pouca força: alunos em fase têm IPP médio de 7,7 a 8,0, e alunos em defasagem severa, de 6,8 a 7,3. A diferença entre os extremos é de cerca de 1 ponto.

### 6b. Cruzamento: faixa de IPP x nível de defasagem (régua harmonizada, 2023 a 2025)

| faixa_ipp | alunos_ano | pct_em_fase | pct_1_fase_atras | pct_2_fases_ou_mais_atras | correlacao_dentro_da_faixa |
|---|---|---|---|---|---|
| 1. IPP até 6,25 | 306 | 39,2 | 40,5 | 20,3 | 0,08 |
| 2. IPP de 6,25 a 7,5 | 1258 | 48,2 | 40,6 | 11,2 | 0,03 |
| 3. IPP de 7,5 a 8,75 | 1173 | 57,6 | 36,1 | 6,3 | 0,11 |
| 4. IPP acima de 8,75 | 309 | 68,3 | 29,8 | 1,9 | 0,08 |

**Leitura.** Entre os alunos com IPP até 6,25, 39,2% estão em fase e 20,3% têm atraso de duas fases ou mais. Entre os de IPP acima de 8,75, 68,3% estão em fase e 1,9% têm esse atraso. **O IPP reforça o IAN, mas não o repete:** a correlação entre os dois é de 0,18 a 0,28. Eles medem coisas diferentes. O IAN compara fase e idade; o IPP é a avaliação de quem acompanha o aluno em sala.

### 6c. Casos em que IPP e defasagem contam histórias diferentes (régua harmonizada)

| ano | alunos_com_ipp | correlacao_ipp_defasagem | em_fase_com_ipp_baixo | atraso_de_2_fases_com_ipp_alto | defasado_com_ipp_muito_alto |
|---|---|---|---|---|---|
| 2023 | 931 | 0,19 | 45 | 20 | 39 |
| 2024 | 1054 | 0,18 | 32 | 14 | 23 |
| 2025 | 1061 | 0,28 | 43 | 3 | 36 |

**Leitura.** Em cada ano há dezenas de alunos em que os dois indicadores contam histórias opostas. Em 2025: 43 alunos em fase com IPP baixo e 36 defasados com IPP muito alto.

### 6d. Os dois grupos divergentes em 2025: como estão nos outros indicadores

| grupo | alunos | ida_medio | ieg_medio | ipv_medio | inde_medio | pct_prioridade_alta |
|---|---|---|---|---|---|---|
| Defasado, mas IPP muito alto (acima de 8,75) | 36 | 7,5 | 9,56 | 9,14 | 8,4 | 0 |
| Em fase, mas IPP baixo (até 6,25) | 43 | 4,35 | 7,43 | 5,08 | 5,89 | 65,1 |
| Demais alunos | 982 | 5,99 | 8,63 | 7,45 | 7,41 | 18,2 |

**Leitura — situações que justificam análise mais aprofundada (2025).**

* **Em fase, mas com IPP baixo (43 alunos):** IDA de 4,35, IPV de 5,08 e INDE de 5,89. O IAN diz que está tudo bem, e os demais indicadores dizem o contrário: 65,1% deles estão em prioridade Alta. É um risco que o IAN esconde.
* **Defasados, mas com IPP muito alto (36 alunos):** IDA de 7,50, IEG de 9,56 e INDE de 8,40. Nenhum está em prioridade Alta. São candidatos a avançar de fase mais rápido.

## 7. Ponto de virada (IPV)
*Quais indicadores têm maior associação com o IPV? Que padrões diferenciam alunos com trajetórias distintas?*

### 7a. Correlação do IPV com cada indicador, por ano

| ano | ipv_x_ipp | ipv_x_ida | ipv_x_ieg | ipv_x_ips | ipv_x_iaa | ipv_x_ian |
|---|---|---|---|---|---|---|
| 2022 |  | 0,62 | 0,59 | 0,21 | 0,24 | 0,11 |
| 2023 | 0,52 | 0,54 | 0,45 | 0,08 | 0,17 | 0,14 |
| 2024 | 0,75 | 0,51 | 0,54 | 0,11 | 0,15 | 0,19 |
| 2025 | 0,81 | 0,66 | 0,58 | 0,37 | 0,19 | 0,36 |

**Leitura.** O indicador mais associado ao IPV é o IPP, e a associação cresce a cada ano: 0,52 (2023), 0,75 (2024) e 0,81 (2025). Em seguida vêm IDA (0,51 a 0,66) e IEG (0,45 a 0,59). IAA, IPS e IAN têm associação fraca. Como IPP e IPV são dados pelo mesmo conselho de pedagogos e professores, a alta da correlação sugere que as duas notas estão ficando redundantes.

### 7a-bis. Peso de cada indicador para explicar o IPV, descontando os demais (regressão linear com variáveis padronizadas)

*(Célula em Python: o resultado aparece no notebook, no Databricks.)*

**Leitura.** Descontando a influência dos demais indicadores, o IPP continua sendo o que mais pesa para explicar o IPV (0,38 em 2023 e cerca de 0,6 em 2024 e 2025), seguido de IDA e IEG (entre 0,16 e 0,29). IPS, IAA e IAN ficam perto de zero. Juntos, os seis indicadores explicam 47% da variação do IPV em 2023, 65% em 2024 e 76% em 2025: a cada ano o IPV traz menos informação nova.

### 7b. Quem atingiu o Ponto de Virada em 2022 (único ano com a marcação)

| grupo | alunos | ipv_minimo | ipv_medio | ida_medio | ieg_medio | iaa_medio | ips_medio | inde_medio | pct_topazio | pct_permaneceu_em_2023 |
|---|---|---|---|---|---|---|---|---|---|---|
| Atingiu o Ponto de Virada | 113 | 8,38 | 8,86 | 7,87 | 9,01 | 9,03 | 7,32 | 8,16 | 60,2 | 87,6 |
| Não atingiu | 747 | 2,5 | 7,01 | 5,82 | 7,72 | 8,61 | 6,84 | 6,87 | 8,3 | 67,1 |

**Leitura.** Em 2022, 113 alunos (13,1%) atingiram o Ponto de Virada. Todos têm IPV de 8,375 ou mais, e nenhum aluno abaixo disso atingiu: na prática, o Ponto de Virada de 2022 foi um corte no IPV. Quem atingiu tem IDA de 7,87 (contra 5,82), IEG de 9,01 (contra 7,72), 60,2% em Topázio (contra 8,3%) e permaneceu mais no ano seguinte (87,6% contra 67,1%).

### 7c. Alunos com IPV de 8,375 ou mais (o corte observado em 2022), por ano

| ano | alunos_avaliados | ipv_no_patamar_do_ponto_de_virada | pct |
|---|---|---|---|
| 2022 | 860 | 113 | 13,1 |
| 2023 | 931 | 326 | 35 |
| 2024 | 1054 | 160 | 15,2 |
| 2025 | 1061 | 306 | 28,8 |

**Leitura.** Aplicando o corte de 2022 aos outros anos, a parcela de alunos no patamar do Ponto de Virada seria 13,1%, 35,0%, 15,2% e 28,8%. Uma variação desse tamanho de um ano para o outro indica que o critério de atribuição do IPV muda entre os anos. **A marcação de quem atingiu o Ponto de Virada só existe em 2022. Voltar a registrá-la permitiria acompanhar o principal objetivo do programa.**

### 7d. Trajetórias: o que muda junto quando o aluno sobe ou cai de Pedra

| movimento_pedra | alunos | ipv_na_origem | variacao_ipv | variacao_ida | variacao_ieg | variacao_ipp | variacao_ips |
|---|---|---|---|---|---|---|---|
| Subiu | 422 | 7,48 | 0,46 | 1,01 | 0,7 | 0,37 | 0,78 |
| Manteve | 1018 | 7,78 | -0,01 | -0,21 | -0,06 | 0,13 | 0,14 |
| Caiu | 561 | 7,67 | -0,86 | -1,59 | -0,88 | -0,63 | -0,89 |

**Leitura — trajetórias distintas.** Os 422 alunos que subiram de Pedra ganharam em média 1,01 ponto de IDA, 0,70 de IEG e 0,46 de IPV. Os 561 que caíram perderam 1,59 de IDA, 0,88 de IEG e 0,86 de IPV. O que mais diferencia as trajetórias é o desempenho, seguido do engajamento. Os dois grupos partiram de IPV parecido (7,48 e 7,67): o nível inicial não distingue quem vai subir de quem vai cair, a variação sim.

### 7e. O IPV de um ano antecipa o que acontece no seguinte?

| faixa_ipv | alunos_ano | pct_permaneceu | inde_no_ano_seguinte | pct_topazio_no_ano_seguinte |
|---|---|---|---|---|
| 1. IPV abaixo de 6,5 | 410 | 54,6 | 6,23 | 4 |
| 2. IPV de 6,5 a 7,5 | 781 | 68 | 6,94 | 12,9 |
| 3. IPV de 7,5 a 8,375 | 994 | 76,1 | 7,49 | 31,1 |
| 4. IPV de 8,375 ou mais | 592 | 83,6 | 8,07 | 58,9 |

**Leitura.** O IPV antecipa o ano seguinte: entre os alunos com IPV abaixo de 6,5, 54,6% permaneceram e 4,0% dos que ficaram chegaram a Topázio. Entre os de IPV de 8,375 ou mais, 83,6% permaneceram e 58,9% estavam em Topázio.

## 8. Visão multidimensional
*Como IDA, IEG, IPS e IPP se relacionam com o INDE? Que combinações estão ligadas aos melhores e aos piores resultados?*

### 8a. Correlação de cada indicador com o INDE, por ano

| ano | inde_x_ida | inde_x_ieg | inde_x_ipv | inde_x_ipp | inde_x_ips | inde_x_ian |
|---|---|---|---|---|---|---|
| 2022 | 0,82 | 0,8 | 0,79 |  | 0,27 | 0,4 |
| 2023 | 0,73 | 0,65 | 0,68 | 0,44 | 0,31 | 0,42 |
| 2024 | 0,8 | 0,79 | 0,76 | 0,64 | 0,22 | 0,37 |
| 2025 | 0,82 | 0,76 | 0,86 | 0,74 | 0,48 | 0,53 |

**Leitura.** IDA (0,73 a 0,82), IEG (0,65 a 0,80) e IPV (0,68 a 0,86) são os indicadores mais ligados ao INDE, o que é coerente com os pesos: cada um vale 20% do índice. O IPP ganha força a cada ano (0,44 → 0,74). O IPS é o menos associado (0,22 a 0,48).

### 8b. Perfil médio de cada Pedra (2023 a 2025): em que indicadores as Pedras mais se distanciam

| pedra | alunos_ano | inde | ida | ieg | ipv | ipp | ips | iaa | ian |
|---|---|---|---|---|---|---|---|---|---|
| Quartzo | 309 | 5,4 | 3,58 | 6,03 | 5,79 | 6,41 | 5,09 | 8,23 | 5,44 |
| Ágata | 714 | 6,57 | 5,08 | 7,71 | 6,87 | 7,14 | 5,85 | 8,44 | 6,11 |
| Ametista | 1126 | 7,52 | 6,56 | 8,78 | 7,71 | 7,62 | 6,21 | 8,67 | 7,06 |
| Topázio | 897 | 8,51 | 7,95 | 9,49 | 8,6 | 8,3 | 7,15 | 9,03 | 8,66 |

**Leitura.** Entre Quartzo e Topázio, a maior distância está no IDA (3,58 contra 7,95) e no IEG (6,03 contra 9,49). A menor está na autoavaliação (8,23 contra 9,03): alunos em Quartzo se avaliam quase tão bem quanto os de Topázio.

### 8c. Combinações de IDA, IEG, IPS e IPP (acima ou abaixo da mediana do ano) e o resultado no INDE. Anos 2024 e 2025

| combinacao | alunos_ano | inde_medio | pct_topazio | pct_quartzo |
|---|---|---|---|---|
| IDA alto · IEG alto · IPS alto · IPP alto | 424 | 8,53 | 82,8 | 0 |
| IDA alto · IEG alto · IPS baixo · IPP alto | 238 | 8,23 | 70,2 | 0 |
| IDA alto · IEG baixo · IPS alto · IPP alto | 131 | 7,9 | 42,7 | 0 |
| IDA alto · IEG alto · IPS alto · IPP baixo | 45 | 7,88 | 44,4 | 0 |
| IDA baixo · IEG alto · IPS alto · IPP alto | 122 | 7,74 | 30,3 | 0 |
| IDA alto · IEG baixo · IPS baixo · IPP alto | 78 | 7,49 | 12,8 | 1,3 |
| IDA alto · IEG alto · IPS baixo · IPP baixo | 56 | 7,48 | 12,5 | 0 |
| IDA baixo · IEG alto · IPS baixo · IPP alto | 61 | 7,41 | 4,9 | 0 |
| IDA alto · IEG baixo · IPS alto · IPP baixo | 41 | 7,38 | 7,3 | 0 |
| IDA baixo · IEG alto · IPS alto · IPP baixo | 55 | 7,29 | 9,1 | 0 |
| IDA alto · IEG baixo · IPS baixo · IPP baixo | 51 | 6,91 | 2 | 11,8 |
| IDA baixo · IEG baixo · IPS alto · IPP alto | 180 | 6,9 | 2,2 | 9,4 |
| IDA baixo · IEG alto · IPS baixo · IPP baixo | 71 | 6,84 | 0 | 9,9 |
| IDA baixo · IEG baixo · IPS baixo · IPP alto | 127 | 6,53 | 0,8 | 20,5 |
| IDA baixo · IEG baixo · IPS alto · IPP baixo | 192 | 6,43 | 0 | 22,4 |
| IDA baixo · IEG baixo · IPS baixo · IPP baixo | 243 | 5,82 | 0 | 56,4 |

**Leitura.** Com os quatro indicadores acima da mediana, 82,8% dos alunos estão em Topázio e nenhum em Quartzo. Com os quatro abaixo, 56,4% estão em Quartzo e nenhum em Topázio. Entre os extremos:

* **IDA e IEG altos garantem um bom resultado mesmo com IPS baixo:** 70,2% em Topázio.
* **IDA e IEG baixos não são compensados por IPS e IPP altos:** 2,2% em Topázio e 9,4% em Quartzo.

O IPS é o indicador que menos muda o resultado.

### 8d. Quando só um dos dois principais indicadores vai bem: IDA x IEG (2023 a 2025)

| desempenho | engajamento | alunos_ano | inde_medio | ipv_medio | pct_topazio | pct_quartzo |
|---|---|---|---|---|---|---|
| IDA 7 ou mais | IEG 8 ou mais | 1117 | 8,21 | 8,36 | 65,7 | 0 |
| IDA 7 ou mais | IEG abaixo de 8 | 140 | 7,41 | 7,55 | 13,6 | 4,3 |
| IDA abaixo de 7 | IEG 8 ou mais | 1046 | 7,29 | 7,5 | 13,7 | 4,2 |
| IDA abaixo de 7 | IEG abaixo de 8 | 743 | 6,23 | 6,54 | 0,1 | 34,9 |

**Leitura.** Chegar a Topázio praticamente exige desempenho **e** engajamento: com os dois altos, 65,7% são Topázio. Com apenas um deles, a parcela cai para cerca de 14%. Com os dois baixos, 34,9% estão em Quartzo e 0,1% em Topázio.

## 9. Identificação de situações de risco
*Que padrões ajudam a identificar alunos que precisam de acompanhamento adicional? Regra de priorização e viabilidade de modelo preditivo.*

A regra está descrita no notebook 03 e gravada em `fato_aluno_ano` (`pontos_de_atencao`, `prioridade_acompanhamento`, `sinais_de_atencao`). Aqui ela é **posta à prova**: o que aconteceu, no ano seguinte, com os alunos de cada faixa. O modelo estatístico está no notebook 07.

### 9a. Cada sinal isolado: o que aconteceu no ano seguinte com quem tinha o sinal (2022 a 2024, fases Alfa a 6)

| sinal | alunos_ano | pct_nao_voltou | pct_saiu_ou_ficou_em_quartzo |
|---|---|---|---|
| 0. Todos os alunos | 2777 | 27,8 | 35,9 |
| 1. IEG abaixo de 7 | 498 | 54,6 | 69,9 |
| 2. IEG de 7 a 8 | 454 | 34,1 | 46,3 |
| 3. IEG de 8 a 9 | 696 | 25,4 | 34,1 |
| 4. IEG de 9 a 10 (referência) | 1129 | 14,8 | 17,9 |
| 5. IDA abaixo de 5 | 616 | 45 | 61 |
| 6. IPV abaixo de 6,5 | 410 | 45,4 | 67,3 |
| 7. Defasagem de 2 fases ou mais | 426 | 38,5 | 53,3 |
| 8. INDE caiu 0,5 ou mais | 301 | 27,2 | 47,2 |

**Leitura.** De cada 100 alunos, 28 não voltam no ano seguinte. Entre os que têm IEG abaixo de 7, são 55. Com IDA abaixo de 5 ou IPV abaixo de 6,5, são 45. O engajamento é o sinal mais forte, e por isso vale até 3 pontos na regra. A queda de INDE não aumenta a saída (27,2%), mas aumenta a chance de o aluno ficar em Quartzo: por isso vale 1 ponto.

### 9b. A pontuação ordena os alunos? Resultado no ano seguinte por pontos de atenção

| pontos_de_atencao | alunos_ano | pct_nao_voltou | pct_quartzo_entre_os_que_ficaram |
|---|---|---|---|
| 0 | 886 | 14 | 1,9 |
| 1 | 615 | 22,3 | 6,8 |
| 2 | 459 | 27,2 | 12,1 |
| 3 | 300 | 39 | 23,5 |
| 4 | 263 | 45,2 | 31,7 |
| 5 | 164 | 61 | 42,9 |
| 6 | 84 | 53,6 | 61,5 |
| 7 | 6 | 66,7 | 100 |

**Leitura.** A pontuação ordena os alunos: a saída vai de 14,0% (0 ponto) a 61,0% (5 pontos). Entre os que ficam, a parcela em Quartzo no ano seguinte vai de 1,9% a 42,9%. As faixas de 6 e 7 pontos têm poucos alunos (84 e 6), então oscilam mais.

### 9c. As três faixas de prioridade, ano a ano. 2024 serve de teste: a regra foi desenhada olhando 2022 e 2023

| ano | prioridade_acompanhamento | alunos | pct_dos_alunos | pct_nao_voltou | pct_das_saidas_do_ano | pct_saiu_ou_ficou_em_quartzo |
|---|---|---|---|---|---|---|
| 2022 | 1. Alta | 196 | 23,4 | 56,1 | 44 | 69,4 |
| 2022 | 2. Média | 253 | 30,2 | 32 | 32,4 | 39,9 |
| 2022 | 3. Baixa | 390 | 46,5 | 15,1 | 23,6 | 16,7 |
| 2023 | 1. Alta | 95 | 10,3 | 47,4 | 18,9 | 67,4 |
| 2023 | 2. Média | 224 | 24,3 | 31,3 | 29,4 | 45,1 |
| 2023 | 3. Baixa | 602 | 65,4 | 20,4 | 51,7 | 24,4 |
| 2024 | 1. Alta | 226 | 22,2 | 50 | 39,9 | 73 |
| 2024 | 2. Média | 282 | 27,7 | 32,3 | 32,2 | 43,6 |
| 2024 | 3. Baixa | 509 | 50 | 15,5 | 27,9 | 18,7 |

**Leitura — a regra funciona em um ano que ela não conhecia.** Os cortes foram escolhidos olhando 2022 e 2023. Em 2024, que serve de teste:

* a prioridade **Alta** reuniu 22,2% dos alunos e 39,9% de todas as saídas. Metade deles (50,0%) não voltou em 2025, e 73,0% saíram ou ficaram em Quartzo;
* a prioridade **Baixa** reuniu metade dos alunos: 15,5% não voltaram.

Um aluno de prioridade Alta teve 3,2 vezes mais chance de sair do que um de prioridade Baixa.

*Limite:* "não voltar" é o aluno não aparecer na base do ano seguinte. A planilha não registra o motivo.

### 9d. A lista de 2025: quantos alunos em cada prioridade, por etapa

| etapa_ensino | alunos_avaliados | prioridade_alta | prioridade_media | prioridade_baixa | pct_alta |
|---|---|---|---|---|---|
| 1. Alfa a Fase 2 (até o 6º ano) | 555 | 131 | 122 | 302 | 23,6 |
| 2. Fases 3 e 4 (7º ao 9º ano) | 224 | 53 | 70 | 101 | 23,7 |
| 3. Fases 5 a 7 (ensino médio) | 282 | 23 | 34 | 225 | 8,2 |

**Leitura — a lista de 2025.** São 207 alunos em prioridade Alta: 131 nas fases iniciais, 53 nas Fases 3 e 4 e 23 no ensino médio. Nas fases até o 9º ano, quase 1 em cada 4 alunos está em prioridade Alta. No ensino médio, 1 em cada 12.

### 9e. Os sinais mais frequentes entre os alunos de prioridade Alta em 2025

| sinais_de_atencao | alunos | inde_medio |
|---|---|---|
| engajamento (IEG) abaixo de 7 · desempenho (IDA) abaixo de 5 · ponto de virada (IPV) abaixo de 6,5 | 31 | 5,48 |
| engajamento (IEG) abaixo de 7 · desempenho (IDA) abaixo de 5 · ponto de virada (IPV) abaixo de 6,5 · INDE caiu 0,5 ou mais | 31 | 5,43 |
| engajamento (IEG) entre 7 e 8 · desempenho (IDA) abaixo de 5 · ponto de virada (IPV) abaixo de 6,5 · INDE caiu 0,5 ou mais | 20 | 5,87 |
| engajamento (IEG) abaixo de 7 · desempenho (IDA) abaixo de 5 | 19 | 6,1 |
| engajamento (IEG) entre 7 e 8 · desempenho (IDA) abaixo de 5 · ponto de virada (IPV) abaixo de 6,5 | 16 | 6,18 |
| engajamento (IEG) entre 8 e 9 · desempenho (IDA) abaixo de 5 · ponto de virada (IPV) abaixo de 6,5 · INDE caiu 0,5 ou mais | 15 | 5,98 |
| engajamento (IEG) abaixo de 7 · desempenho (IDA) abaixo de 5 · INDE caiu 0,5 ou mais | 11 | 5,88 |
| engajamento (IEG) abaixo de 7 · ponto de virada (IPV) abaixo de 6,5 · INDE caiu 0,5 ou mais | 10 | 5,45 |
| engajamento (IEG) entre 7 e 8 · desempenho (IDA) abaixo de 5 · INDE caiu 0,5 ou mais | 10 | 6,29 |
| engajamento (IEG) abaixo de 7 · desempenho (IDA) abaixo de 5 · ponto de virada (IPV) abaixo de 6,5 · defasagem de 2 fases ou mais · INDE caiu 0,5 ou mais | 10 | 4,37 |

**Leitura.** A combinação mais comum na prioridade Alta junta engajamento baixo, IDA abaixo de 5 e IPV abaixo de 6,5. Dos 207 alunos, 174 têm IDA abaixo de 5, 161 têm IPV abaixo de 6,5 e 126 têm IEG abaixo de 7. O campo `sinais_de_atencao` permite que cada aluno da lista chegue à equipe com o motivo, e não só com a nota.

## 10. Efetividade do programa
*Os indicadores sugerem evolução positiva ao longo de Quartzo, Ágata, Ametista e Topázio? Que evidências sustentam isso e o que impede atribuir as mudanças só ao programa?*

### 10a. Fotografia de cada ano: distribuição das Pedras e INDE médio (alunos avaliados)

| ano | alunos_avaliados | inde_medio | pct_quartzo | pct_agata | pct_ametista | pct_topazio | pct_inde_8_ou_mais |
|---|---|---|---|---|---|---|---|
| 2022 | 860 | 7,04 | 15,3 | 29,1 | 40,5 | 15,1 | 16,7 |
| 2023 | 931 | 7,34 | 7,7 | 26,4 | 40,9 | 24,9 | 24,9 |
| 2024 | 1054 | 7,4 | 10,6 | 21,3 | 37,1 | 30,9 | 30,9 |
| 2025 | 1061 | 7,38 | 11,8 | 22,9 | 33,4 | 32 | 32 |

**Leitura — a fotografia.** O INDE médio subiu de 7,04 (2022) para 7,34, 7,40 e 7,38. A parcela em Topázio dobrou, de 15,1% para 32,0%, e a de Quartzo caiu de 15,3% para 11,8%. Olhando só para isso, a resposta seria "sim, há evolução positiva".

*Cuidado com 2022:* naquele ano os cortes da Pedra seguiram a média e o desvio-padrão do INDE do ano (6,02, 7,04 e 8,05), o que deixa cerca de 15% dos alunos em cada ponta. Com o corte fixo de 8 pontos, 2022 teria 16,7% no patamar de Topázio. A alta até 32,0% continua existindo.

### 10b. Filme: os MESMOS alunos, de um ano para o outro

| transicao | alunos | variacao_media_inde | margem_de_erro | pct_subiu_de_pedra | pct_manteve | pct_caiu_de_pedra |
|---|---|---|---|---|---|---|
| 2022 → 2023 | 570 | -0,02 | 0,06 | 24,4 | 51,2 | 24,4 |
| 2023 → 2024 | 678 | -0,05 | 0,06 | 24,2 | 50 | 25,8 |
| 2024 → 2025 | 753 | -0,22 | 0,06 | 15,8 | 51,4 | 32,8 |

**Leitura — o filme.** Acompanhando os mesmos alunos, o INDE não sobe: -0,02 e -0,05 (dentro da margem de erro) e -0,22 em 2024 → 2025 (fora da margem). Nas duas primeiras transições, a parcela que sobe de Pedra é igual à que cai (24% e 24%; 24% e 26%). Na última, 15,8% sobem e 32,8% caem.

**A fotografia melhora e o filme não.** As consultas seguintes explicam a diferença.

### 10c. Matriz de transição de Pedra (todas as transições): de cada 100 alunos de uma Pedra, onde estavam no ano seguinte

| pedra_origem | alunos | foi_para_quartzo | foi_para_agata | foi_para_ametista | foi_para_topazio | variacao_media_inde |
|---|---|---|---|---|---|---|
| Quartzo | 134 | 49,3 | 40,3 | 9,7 | 0,7 | 0,47 |
| Ágata | 448 | 22,5 | 44 | 28,3 | 5,1 | 0 |
| Ametista | 842 | 6,3 | 24,5 | 45 | 24,2 | -0,16 |
| Topázio | 577 | 1 | 4,5 | 29,3 | 65,2 | -0,24 |

**Leitura.** Metade dos alunos mantém a Pedra de um ano para o outro. Quem está em Quartzo sobe em média 0,47 ponto de INDE, e quem está em Topázio cai 0,24. Parte disso é regressão à média: notas extremas tendem a voltar para o centro, com ou sem programa. Por isso "metade dos alunos em Quartzo subiu de Pedra" não pode ser lido, sozinho, como efeito do programa.

### 10d. Quem fica e quem sai: permanência no ano seguinte por Pedra (fases Alfa a 6)

| pedra | alunos_ano | pct_permaneceu | pct_permaneceu_2022 | pct_permaneceu_2023 | pct_permaneceu_2024 |
|---|---|---|---|---|---|
| Quartzo | 302 | 44,4 | 40 | 58,3 | 40 |
| Ágata | 714 | 63,4 | 66 | 62,4 | 61,8 |
| Ametista | 1102 | 77,1 | 76,3 | 80,9 | 74,2 |
| Topázio | 659 | 86,3 | 91,4 | 80,7 | 88,4 |

**Leitura — quem fica e quem sai.** A permanência depende da Pedra: 86,3% dos alunos em Topázio voltam no ano seguinte, contra 44,4% dos alunos em Quartzo. A cada ano, a base perde mais alunos de nota baixa do que de nota alta. Isso melhora a fotografia mesmo que ninguém evolua.

### 10e. Quem entra: INDE dos novatos x veteranos em cada ano

| ano | novatos | inde_novatos | veteranos | inde_veteranos |
|---|---|---|---|---|
| 2022 | 398 | 7,07 | 462 | 7,01 |
| 2023 | 356 | 7,52 | 575 | 7,23 |
| 2024 | 347 | 7,41 | 707 | 7,39 |
| 2025 | 295 | 7,37 | 766 | 7,38 |

**Leitura — quem entra.** Os novatos entram com INDE igual ou maior que o dos veteranos: 7,52 contra 7,23 em 2023, e empate nos outros anos. A entrada de novos alunos não puxa a média para baixo.

### 10f. Mais tempo de casa, INDE maior? INDE médio por anos no programa

| anos_no_programa | alunos_ano | inde_medio | inde_2022 | inde_2023 | inde_2024 | inde_2025 |
|---|---|---|---|---|---|---|
| 0 | 1396 | 7,33 | 7,07 | 7,52 | 7,41 | 7,37 |
| 1 | 890 | 7,33 | 7,15 | 7,28 | 7,45 | 7,35 |
| 2 | 525 | 7,33 | 7,14 | 7,41 | 7,37 | 7,3 |
| 3 | 416 | 7,18 | 6,93 | 7,32 | 7,33 | 7,28 |
| 4 | 248 | 7,13 | 6,86 | 7,2 | 7,46 | 7,16 |
| 5 ou mais | 431 | 7,32 | 6,92 | 6,9 | 7,35 | 7,8 |

**Leitura.** Se o programa elevasse o INDE a cada ano de permanência, alunos com mais tempo de casa teriam INDE maior. Não é o que a base mostra: 7,33 no primeiro, no segundo e no terceiro ano, 7,18 no quarto e 7,13 no quinto. O grupo de 5 anos ou mais (7,32) é formado por quem resistiu à saída.

### 10g. Trajetória de quem foi avaliado nos quatro anos (2022 a 2025): a coorte mais longa

| ano | alunos | inde_medio | ida_medio | ieg_medio | pct_topazio | pct_em_fase_harmonizado |
|---|---|---|---|---|---|---|
| 2022 | 322 | 7,52 | 6,93 | 8,71 | 28 | 36,6 |
| 2023 | 322 | 7,53 | 6,99 | 8,96 | 31,4 | 42,9 |
| 2024 | 322 | 7,59 | 6,49 | 8,31 | 40,1 | 68 |
| 2025 | 322 | 7,45 | 6,12 | 8,76 | 37,6 | 75,8 |

**Leitura — a coorte mais longa.** Os 322 alunos avaliados nos quatro anos têm INDE estável (7,52 → 7,53 → 7,59 → 7,45) e IDA em queda (6,93 → 6,12), pelo motivo visto na pergunta 2. O que muda de forma consistente é a adequação de nível: de 36,6% para 75,8% em fase.

**Resposta à pergunta 10**

* **Há evidência de evolução positiva** na adequação de nível: os mesmos alunos recuperam atraso em todos os anos.
* **Não há evidência de evolução do INDE** entre os alunos que permanecem. A melhora na distribuição das Pedras vem, em boa parte, de quem fica e de quem sai.

**O que impede atribuir as mudanças só ao programa**

1. Não há grupo de comparação (alunos parecidos fora do programa).
2. A permanência é seletiva: saem mais os alunos de nota baixa.
3. Regressão à média nas pontas.
4. Os instrumentos mudam: Pedra de 2022, IPS e autoavaliação de 2023, fases de 2025.
5. O IDA não é comparável entre fases.
6. São só quatro anos, e 42% dos alunos aparecem em um único ano.

## 11. Insights, oportunidades e criatividade analítica
*Descobertas que as perguntas anteriores não cobrem.*

### 11a. O erro silencioso do RA: se 2025 fosse cruzado com 2024 pelo RA da planilha

| ras_iguais_em_2024_e_2025 | pct_mesmo_ano_de_nascimento | pct_mesmo_genero | variacao_inde_que_seria_calculada_errada |
|---|---|---|---|
| 621 | 6,3 | 48,6 | 0,01 |

**Insight 1 — o erro silencioso do RA.** Se 2025 fosse cruzado com 2024 pelo RA da planilha, 621 "alunos" seriam encontrados, mas só 6,3% com o mesmo ano de nascimento. A variação de INDE calculada assim seria +0,01. A variação real, com o de-para, é -0,22. O erro não gera mensagem nenhuma e esconde justamente a queda. **Oportunidade:** manter um identificador único e permanente do aluno em todas as edições do PEDE.

### 11b. Escola pública x privada com bolsa: a distância entre os dois grupos dentro do programa (2025)

| tipo_instituicao | alunos | inde_medio | ida_medio | ieg_medio | pct_topazio | pct_prioridade_alta |
|---|---|---|---|---|---|---|
| Pública | 906 | 7,2 | 5,74 | 8,48 | 25,2 | 22,7 |
| Privada com bolsa ou parceria | 132 | 8,49 | 7,49 | 9,48 | 75 | 0 |

**Insight 2 — dois programas dentro do programa.** Em 2025, os alunos de escola privada com bolsa ou parceria têm INDE de 8,49 e 75,0% em Topázio. Os de escola pública têm 7,20 e 25,2%. Nenhum bolsista está em prioridade Alta, contra 22,7% dos alunos de escola pública. **Oportunidade:** separar os dois grupos em qualquer meta ou comparação. A bolsa pode ser causa (escola melhor) ou consequência (só os melhores são indicados), e a base não permite distinguir.

### 11c. Matemática, Português e Inglês: onde o IDA perde pontos (2025, por etapa)

| etapa_ensino | alunos | matematica | portugues | ingles | pct_matematica_abaixo_de_5 | pct_portugues_abaixo_de_5 |
|---|---|---|---|---|---|---|
| 1. Alfa a Fase 2 (até o 6º ano) | 555 | 5,7 | 5,98 |  | 35 | 27,2 |
| 2. Fases 3 e 4 (7º ao 9º ano) | 224 | 5,36 | 5,41 | 5,58 | 40,2 | 37,5 |
| 3. Fases 5 a 7 (ensino médio) | 282 | 5,88 | 6,9 | 7,03 | 34,1 | 11,5 |

**Insight 3 — Matemática é o gargalo.** Em 2025, de 34% a 40% dos alunos têm nota de Matemática abaixo de 5 em todas as etapas. Em Português, a parcela cai para 11,5% no ensino médio. **Oportunidade:** reforço de Matemática nas Fases 3 e 4, que têm o IDA mais baixo e estável do programa.

### 11d. Novatos: o primeiro ano é o de maior risco de saída?

| tempo_de_casa | alunos_ano | pct_nao_voltou | ieg_medio | pct_prioridade_alta |
|---|---|---|---|---|
| 1. Novato (primeiro ano) | 1089 | 32 | 8,39 | 13,8 |
| 2. Segundo ano | 641 | 26,5 | 8,3 | 17,8 |
| 3. Terceiro ano | 340 | 22,6 | 8,23 | 21,5 |
| 4. Quatro anos ou mais | 707 | 24,9 | 7,98 | 25,5 |

**Insight 4 — o primeiro ano é o de maior saída, e a regra enxerga menos os novatos.** 32,0% dos novatos não voltam no segundo ano, contra 22,6% a 26,5% nos anos seguintes. Mas só 13,8% dos novatos caem em prioridade Alta, porque ainda não têm histórico de queda de INDE. **Oportunidade:** acompanhamento próprio para o primeiro ano, com atenção ao engajamento nos primeiros meses.

---

## Recomendações priorizadas

| # | Ação | Evidência | Impacto | Viabilidade |
|---|---|---|---|---|
| 1 | Acompanhar a lista de 207 alunos de prioridade Alta de 2025, começando pelo engajamento | Em 2024, metade dos alunos nessa faixa não voltou | Alto | Alta: a lista já está na camada Gold |
| 2 | Tratar autoavaliação não respondida como dado ausente, não como zero | 155 de 186 alunos mudariam de Pedra em 2023 | Alto | Alta: mudança de regra de cálculo |
| 3 | Manter um identificador único do aluno entre as edições do PEDE | Sem o de-para, a comparação com 2025 fica errada | Alto | Alta |
| 4 | Publicar o IAN de 2025 também pela régua anterior, no ano de transição | 41,8% em fase pela régua nova, 66,5% pela anterior | Médio | Alta: cálculo já feito |
| 5 | Acompanhamento próprio para novatos | 32% não voltam no segundo ano | Alto | Média: exige rotina nova |
| 6 | Reforço de Matemática nas Fases 3 e 4 | 40% com nota abaixo de 5 | Alto | Média |
| 7 | Reforçar a passagem de fase nas séries iniciais (do Alfa para as Fases 1 e 2), com nivelamento no início do ano | Em 2025, o IDA de quem avançou de fase caiu 0,64 ponto, contra 0,20 de quem ficou; a queda se concentra em quem vinha do Alfa e das Fases 1 e 2 | Alto | Média |
| 8 | Rever os 43 alunos "em fase com IPP baixo" e os 36 "defasados com IPP alto" | Indicadores em direções opostas | Médio | Alta: listas nominais |
| 9 | Voltar a registrar Ponto de Virada, indicação de bolsa e recomendação da psicologia | Só existem em 2022 | Médio | Média |
| 10 | Registrar o motivo da saída do aluno | Hoje a saída só é inferida pela ausência na base | Alto | Média |
| 11 | Documentar mudanças de instrumento (IPS de 2023, cortes de Pedra) | Séries com quebra sem explicação | Médio | Alta |
