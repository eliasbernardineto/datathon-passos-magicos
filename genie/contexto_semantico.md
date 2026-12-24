# Agente Genie: contexto de negócio e semântica

> Documento gerado por `tests/gerar_documentacao.py`. Não edite à mão: altere o notebook de origem e gere de novo.

Tudo o que está aqui é enviado ao agente pelo notebook `08_genie_agente`. O arquivo `genie/espaco_genie.json` é a configuração completa, no formato da API.

## 1. Dados que o agente enxerga

| Objeto | Para que serve |
|---|---|
| `workspace.passos_gold.dim_aluno` | Uma linha por aluno: gênero, ano de ingresso, anos em que aparece na base, primeira e última Pedra e trajetória. Use para perfil e trajetória de alunos. |
| `workspace.passos_gold.dim_fase` | Descrição das fases: ano escolar, idade ideal, fase na escala comparável e fórmula do INDE. A estrutura de fases mudou em 2025. |
| `workspace.passos_gold.dim_indicador` | Dicionário dos indicadores: o que cada um mede, como é calculado, peso no INDE, anos disponíveis e cuidados de interpretação. |
| `workspace.passos_gold.fato_aluno_ano` | Tabela principal. Uma linha por aluno e ano (2022 a 2025), com indicadores, fase, defasagem, Pedra, variação em relação ao ano anterior, permanência no ano seguinte e prioridade de acompanhamento. Use esta tabela para quase todas as perguntas. |
| `workspace.passos_gold.fato_transicao_anual` | Uma linha por aluno e par de anos seguidos em que ele foi avaliado nos dois (2022→2023, 2023→2024, 2024→2025), com valores de origem, destino e variação de cada indicador. Use para perguntas sobre a evolução dos MESMOS alunos. |
| `workspace.passos_gold.qualidade_dados` | Resultado das verificações de qualidade dos dados (OK, Alerta ou Falha), com as limitações conhecidas da base. |
| `workspace.passos_gold.metricas_pede` (metric view) | Métricas oficiais do projeto (INDE médio, % em fase, % Topázio, permanência, % em prioridade Alta etc.). Consulte com MEASURE(nome_da_medida) e GROUP BY nas dimensões. |

O significado de cada coluna vem dos comentários do Unity Catalog ([dicionário de dados](../docs/dicionario_de_dados.md)). Na configuração do agente entram os complementos abaixo: sinônimos usados por quem pergunta e colunas de categoria, para o Genie reconhecer valores como "Topázio" ou "Alta".

| Tabela | Coluna | Sinônimos | Categoria? |
|---|---|---|---|
| `dim_aluno` | `trajetoria_pedra` | trajetória, histórico de pedras |  |
| `dim_aluno` | `ultima_pedra` | pedra mais recente | sim |
| `fato_aluno_ano` | `ano` | ano de referência, edição do PEDE |  |
| `fato_aluno_ano` | `defasagem_harmonizada` | fases de atraso, anos de atraso |  |
| `fato_aluno_ano` | `etapa_ensino` | etapa, ciclo | sim |
| `fato_aluno_ano` | `faixa_ida` | faixa de desempenho | sim |
| `fato_aluno_ano` | `faixa_ieg` | faixa de engajamento | sim |
| `fato_aluno_ano` | `fase_harmonizada_nome` | fase, fase comparável, nível | sim |
| `fato_aluno_ano` | `genero` | gênero, sexo | sim |
| `fato_aluno_ano` | `iaa` | autoavaliação, percepção do aluno |  |
| `fato_aluno_ano` | `ian` | adequação de nível, adequação ao nível |  |
| `fato_aluno_ano` | `id_aluno` | aluno, estudante, RA, matrícula |  |
| `fato_aluno_ano` | `ida` | desempenho acadêmico, desempenho, rendimento, notas |  |
| `fato_aluno_ano` | `ieg` | engajamento, participação, entrega de tarefas |  |
| `fato_aluno_ano` | `inde` | índice de desenvolvimento educacional, nota geral, índice geral |  |
| `fato_aluno_ano` | `ingressante_no_ano` | novato, calouro, entrou no ano |  |
| `fato_aluno_ano` | `ipp` | psicopedagógico, avaliação psicopedagógica |  |
| `fato_aluno_ano` | `ips` | psicossocial, aspectos psicossociais |  |
| `fato_aluno_ano` | `ipv` | ponto de virada |  |
| `fato_aluno_ano` | `linha_origem` | (coluna técnica, escondida do agente) | |
| `fato_aluno_ano` | `movimento_pedra` | mudança de pedra, subiu ou caiu de pedra | sim |
| `fato_aluno_ano` | `nivel_defasagem` | defasagem oficial | sim |
| `fato_aluno_ano` | `nivel_defasagem_harmonizado` | defasagem, defasagem comparável, atraso escolar | sim |
| `fato_aluno_ano` | `nota_ingles` | inglês |  |
| `fato_aluno_ano` | `nota_matematica` | matemática |  |
| `fato_aluno_ano` | `nota_portugues` | português |  |
| `fato_aluno_ano` | `pedra` | classificação, pedra-conceito, faixa do INDE | sim |
| `fato_aluno_ano` | `perfil_autoavaliacao` | coerência da autoavaliação | sim |
| `fato_aluno_ano` | `pontos_de_atencao` | pontuação de risco, pontos de risco |  |
| `fato_aluno_ano` | `presente_no_ano_seguinte` | permanência, continuou no programa, retenção |  |
| `fato_aluno_ano` | `prioridade_acompanhamento` | risco, nível de risco, prioridade, alunos em risco | sim |
| `fato_aluno_ano` | `ra_origem` | (coluna técnica, escondida do agente) | |
| `fato_aluno_ano` | `sinais_de_atencao` | motivos do risco, sinais de risco |  |
| `fato_aluno_ano` | `situacao_avaliacao` | situação da avaliação | sim |
| `fato_aluno_ano` | `tipo_instituicao` | tipo de escola, rede de ensino, escola pública ou privada | sim |
| `fato_transicao_anual` | `movimento_pedra` | mudança de pedra | sim |
| `fato_transicao_anual` | `pedra_destino` | pedra no segundo ano | sim |
| `fato_transicao_anual` | `pedra_origem` | pedra no primeiro ano | sim |
| `fato_transicao_anual` | `transicao` | par de anos, de um ano para o outro | sim |
| `fato_transicao_anual` | `variacao_ida` | evolução do desempenho |  |
| `fato_transicao_anual` | `variacao_inde` | evolução do INDE, diferença do INDE |  |
| `qualidade_dados` | `grupo` | tipo de verificação | sim |
| `qualidade_dados` | `resultado` | situação da verificação | sim |

## 2. Relacionamento entre as tabelas

| De | Para | Condição | Tipo | Uso |
|---|---|---|---|---|
| `fato_transicao_anual` | `dim_aluno` | ``fato_transicao_anual`.`id_aluno` = `dim_aluno`.`id_aluno`` | many to one | Atributos fixos do aluno para análises dos mesmos alunos em dois anos. |
| `fato_aluno_ano` | `dim_aluno` | ``fato_aluno_ano`.`id_aluno` = `dim_aluno`.`id_aluno`` | many to one | Atributos fixos do aluno (ano de ingresso, trajetória de Pedras). |
| `fato_aluno_ano` | `dim_fase` | ``fato_aluno_ano`.`estrutura_fases` = `dim_fase`.`estrutura_fases` AND `fato_aluno_ano`.`fase` = `dim_fase`.`fase_num`` | many to one | Descrição da fase original do ano (ano escolar, idade ideal, fórmula do INDE). |

## 3. Instruções gerais (contexto de negócio, níveis de agregação, regras de cálculo e limites de interpretação)

Texto enviado ao agente, sem alterações:

```text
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
```

## 4. Métricas, filtros e dimensões em SQL

As mesmas fórmulas da metric view `passos_gold.metricas_pede`, escritas sobre `fato_aluno_ano`.

| Tipo | Nome | SQL | Sinônimos | Observação |
|---|---|---|---|---|
| Medida | % de alunos em fase (régua comparável) | `100 * AVG(CASE WHEN fato_aluno_ano.avaliado THEN CASE WHEN fato_aluno_ano.nivel_defasagem_harmonizado = 'Em fase' THEN 1.0 ELSE 0.0 END END)` | percentual em fase, adequação de nível | Calculada só entre os alunos avaliados. Use esta medida para comparar anos: a régua oficial mudou em 2025. |
| Medida | INDE médio | `AVG(fato_aluno_ano.inde)` | média do INDE |  |
| Medida | Taxa de permanência no ano seguinte (%) | `100 * AVG(CASE WHEN fato_aluno_ano.avaliado AND fato_aluno_ano.fase_harmonizada <= 6 AND fato_aluno_ano.presente_no_ano_seguinte IS NOT NULL THEN CASE WHEN fato_aluno_ano.presente_no_ano_seguinte THEN 1.0 ELSE 0.0 END END)` | permanência, retenção, taxa de retenção | Alunos avaliados das fases Alfa a 6 que aparecem na base do ano seguinte. Não existe para 2025. |
| Medida | % de alunos na Pedra Topázio | `100 * AVG(CASE WHEN fato_aluno_ano.avaliado THEN CASE WHEN fato_aluno_ano.pedra = 'Topázio' THEN 1.0 ELSE 0.0 END END)` | percentual Topázio | Calculada só entre os alunos avaliados. |
| Medida | % de alunos em prioridade Alta | `100 * AVG(CASE WHEN fato_aluno_ano.avaliado THEN CASE WHEN fato_aluno_ano.prioridade_acompanhamento = '1. Alta' THEN 1.0 ELSE 0.0 END END)` | percentual em risco, taxa de risco | Calculada só entre os alunos avaliados. |
| Medida | % de alunos na Pedra Quartzo | `100 * AVG(CASE WHEN fato_aluno_ano.avaliado THEN CASE WHEN fato_aluno_ano.pedra = 'Quartzo' THEN 1.0 ELSE 0.0 END END)` | percentual Quartzo | Calculada só entre os alunos avaliados. |
| Medida | Quantidade de alunos | `COUNT(DISTINCT fato_aluno_ano.id_aluno)` | número de alunos, total de alunos, quantos alunos |  |
| Filtro | Alunos avaliados | `fato_aluno_ano.avaliado = TRUE` | com INDE |  |
| Filtro | Alunos em prioridade Alta | `fato_aluno_ano.prioridade_acompanhamento = '1. Alta'` | alunos em risco, alto risco |  |
| Filtro | Fases Alfa a 6 | `fato_aluno_ano.fase_harmonizada <= 6` | base da permanência | Use nas análises de permanência. |
| Filtro | Alunos defasados (régua comparável) | `fato_aluno_ano.nivel_defasagem_harmonizado IN ('Moderada', 'Severa')` | atrasados, com defasagem |  |
| Filtro | Ano mais recente | `fato_aluno_ano.ano = 2025` | ano atual, último ano |  |
| Dimensão | Em fase ou defasado (régua comparável) | `CASE WHEN fato_aluno_ano.nivel_defasagem_harmonizado = 'Em fase' THEN 'Em fase' ELSE 'Defasado' END` | em fase ou defasado |  |
| Dimensão | Novato ou veterano | `CASE WHEN fato_aluno_ano.ingressante_no_ano THEN 'Novato' ELSE 'Veterano' END` | novato, veterano |  |

## 5. Perguntas de negócio sugeridas

Aparecem na tela inicial do agente.

1. A autoavaliação dos alunos é coerente com o desempenho?
2. Como evoluiu o percentual de alunos em fase de 2022 a 2025 na régua comparável?
3. Como mudou a distribuição das Pedras de 2022 a 2025?
4. Em quais fases estão os alunos com defasagem em 2025?
5. Novatos e veteranos têm resultados diferentes?
6. O desempenho (IDA) dos mesmos alunos melhorou ou piorou de 2024 para 2025?
7. Quais limitações dos dados devo considerar antes de tirar conclusões?
8. Quais sinais de atenção são mais comuns entre os alunos de prioridade Alta?
9. Qual a relação entre engajamento (IEG) e permanência no programa?
10. Quantos alunos estão em prioridade Alta em 2025 e em quais fases?

## 6. Consultas de exemplo

Ensinam ao agente os padrões que mais geram erro.

**Qual a taxa de permanência no ano seguinte por faixa de engajamento?**

*Quando usar:* Padrão para qualquer pergunta de permanência, retenção ou saída: só avaliados, fases Alfa a 6, anos com ano seguinte conhecido.

```sql
SELECT faixa_ieg,
       COUNT(DISTINCT id_aluno) AS alunos,
       ROUND(100 * AVG(CASE WHEN presente_no_ano_seguinte THEN 1.0 ELSE 0.0 END), 1) AS taxa_permanencia
FROM workspace.passos_gold.fato_aluno_ano
WHERE avaliado
  AND fase_harmonizada <= 6
  AND presente_no_ano_seguinte IS NOT NULL
GROUP BY faixa_ieg
ORDER BY faixa_ieg
```

**Quais sinais de atenção são mais frequentes entre os alunos de prioridade Alta em 2025?**

*Quando usar:* A coluna sinais_de_atencao guarda vários sinais separados por ' · '. Use split e explode para contar cada um.

```sql
SELECT sinal,
       COUNT(DISTINCT id_aluno) AS alunos
FROM workspace.passos_gold.fato_aluno_ano
LATERAL VIEW explode(split(sinais_de_atencao, ' · ')) s AS sinal
WHERE ano = 2025
  AND prioridade_acompanhamento = '1. Alta'
GROUP BY sinal
ORDER BY alunos DESC
```

**Como evoluiu o INDE médio e a quantidade de alunos avaliados por ano?**

*Quando usar:* Padrão para média de indicador por ano.

```sql
SELECT ano,
       COUNT(DISTINCT id_aluno) AS alunos_avaliados,
       ROUND(AVG(inde), 2)      AS inde_medio
FROM workspace.passos_gold.fato_aluno_ano
WHERE avaliado
GROUP BY ano
ORDER BY ano
```

**Liste os alunos de prioridade Alta de uma fase em 2025, do maior para o menor número de pontos.**

*Quando usar:* Padrão para listas de acompanhamento. O parâmetro fase recebe valores como 'Alfa', 'Fase 1', 'Fase 2'.

```sql
SELECT id_aluno, fase_harmonizada_nome AS fase, turma, pontos_de_atencao, sinais_de_atencao,
       ROUND(ieg, 1) AS ieg, ROUND(ida, 1) AS ida, ROUND(ipv, 1) AS ipv, ROUND(inde, 2) AS inde
FROM workspace.passos_gold.fato_aluno_ano
WHERE ano = 2025
  AND prioridade_acompanhamento = '1. Alta'
  AND fase_harmonizada_nome = :fase
ORDER BY pontos_de_atencao DESC, inde ASC
```

**Quais limitações dos dados devo considerar?**

*Quando usar:* Use para perguntas sobre qualidade, confiabilidade ou limitações da base.

```sql
SELECT id_verificacao, grupo, verificacao, valor_observado, detalhe
FROM workspace.passos_gold.qualidade_dados
WHERE resultado = 'Alerta'
ORDER BY id_verificacao
```

**Novatos e veteranos têm INDE e permanência diferentes?**

*Quando usar:* Padrão para comparar grupos de alunos em mais de uma métrica.

```sql
SELECT ano,
       CASE WHEN ingressante_no_ano THEN 'Novato' ELSE 'Veterano' END AS tempo_de_casa,
       COUNT(DISTINCT id_aluno) AS alunos,
       ROUND(AVG(inde), 2)      AS inde_medio,
       ROUND(100 * AVG(CASE WHEN fase_harmonizada <= 6 AND presente_no_ano_seguinte IS NOT NULL
                            THEN CASE WHEN presente_no_ano_seguinte THEN 1.0 ELSE 0.0 END END), 1) AS taxa_permanencia
FROM workspace.passos_gold.fato_aluno_ano
WHERE avaliado
GROUP BY ano, CASE WHEN ingressante_no_ano THEN 'Novato' ELSE 'Veterano' END
ORDER BY ano, tempo_de_casa
```

**Qual a distribuição percentual das Pedras em cada ano?**

*Quando usar:* Use só quando a pergunta pede TODAS as categorias lado a lado. Para o percentual de uma única categoria, use AVG(CASE WHEN ...) sem filtrar a categoria.

```sql
SELECT ano,
       pedra,
       COUNT(*) AS alunos,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY ano), 1) AS pct_dos_avaliados
FROM workspace.passos_gold.fato_aluno_ano
WHERE avaliado
GROUP BY ano, pedra, pedra_ordem
ORDER BY ano, pedra_ordem
```

**Como variou o INDE dos mesmos alunos de um ano para o outro?**

*Quando usar:* Padrão para evolução dos MESMOS alunos. Troque inde por ida, ieg, iaa, ips, ipp ou ipv.

```sql
SELECT transicao,
       COUNT(*)                     AS alunos_nos_dois_anos,
       ROUND(AVG(inde_origem), 2)   AS inde_medio_no_primeiro_ano,
       ROUND(AVG(inde_destino), 2)  AS inde_medio_no_segundo_ano,
       ROUND(AVG(variacao_inde), 2) AS variacao_media
FROM workspace.passos_gold.fato_transicao_anual
GROUP BY transicao
ORDER BY transicao
```
