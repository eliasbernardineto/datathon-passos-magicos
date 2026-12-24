# Qualidade dos dados: evidências de validação

> Documento gerado por `tests/gerar_documentacao.py`. Não edite à mão: altere o notebook de origem e gere de novo.

O notebook `04_qualidade_dados` roda estas verificações a cada execução do pipeline e grava o resultado em `passos_gold.qualidade_dados`. A página 5 do dashboard mostra a mesma tabela.

**Resultado desta execução:** 24 verificações OK, 16 alertas e 0 falhas.

* **OK**: a regra foi atendida.
* **Alerta**: limitação conhecida da planilha de origem, tratada e documentada. Não impede o uso, mas pede cuidado na leitura.
* **Falha**: invalida as análises e precisa ser corrigida antes de usar os dados. O pipeline para se houver alguma.


## Reconciliação

| Id | Tabela | O que é verificado | Resultado | Observado | Esperado | Detalhe |
|---|---|---|---|---|---|---|
| R01 | `passos_silver.pede_padronizado` | Linhas da Silver padronizada = soma das linhas das quatro abas na Bronze | **OK** | 4092 | 4092 | Nenhuma linha da planilha é perdida ou duplicada na padronização. |
| R02 | `passos_silver.aluno_ano` | Linhas de aluno_ano = linhas padronizadas menos os registros duplicados na origem | **OK** | 4091 | 4091 | Registros duplicados removidos: 1 (mesmo aluno em duas linhas da aba de 2025). |
| R03 | `passos_gold.fato_aluno_ano` | Linhas da tabela principal da Gold = linhas de aluno_ano na Silver | **OK** | 4091 | 4091 | A Gold não filtra alunos: quem não foi avaliado continua na tabela, com indicadores nulos. |
| R04 | `passos_bronze.controle_carga` | Arquivo de origem é a versão usada no projeto (SHA-256) | **OK** | 5012427bd235b7edf28746d771344c60481547c515b693e3771091b05b69fcd4 | 5012427bd235b7edf28746d771344c60481547c515b693e3771091b05b69fcd4 | Se o hash for outro, a planilha mudou no repositório da FIAP e os números das análises podem mudar. |

## Chaves

| Id | Tabela | O que é verificado | Resultado | Observado | Esperado | Detalhe |
|---|---|---|---|---|---|---|
| C01 | `passos_gold.fato_aluno_ano` | Chave (id_aluno, ano) sem repetição | **OK** | 0 | 0 | Quantidade de linhas com chave repetida. |
| C02 | `passos_gold.dim_aluno` | Chave id_aluno sem repetição | **OK** | 0 | 0 | Alunos distintos: 1969 |
| C03 | `passos_gold.fato_aluno_ano` | Todo id_aluno da tabela principal existe em dim_aluno | **OK** | 0 | 0 | Linhas órfãs (sem cadastro do aluno). |

## Domínios

| Id | Tabela | O que é verificado | Resultado | Observado | Esperado | Detalhe |
|---|---|---|---|---|---|---|
| D01 | `passos_gold.fato_aluno_ano` | Indicadores e INDE entre 0 e 10 | **OK** | 0 | 0 | Linhas com INDE, IAN, IDA, IEG, IAA, IPS, IPP ou IPV fora da escala. |
| D02 | `passos_gold.fato_aluno_ano` | Gênero preenchido e padronizado (Feminino ou Masculino) | **OK** | 0 | 0 | Linhas com gênero nulo ou fora do domínio. |
| D03 | `passos_gold.fato_aluno_ano` | Todo aluno avaliado tem Pedra, e a Pedra é uma das quatro | **OK** | 0 | 0 | Alunos com INDE e sem Pedra válida. |

## Regras de negócio

| Id | Tabela | O que é verificado | Resultado | Observado | Esperado | Detalhe |
|---|---|---|---|---|---|---|
| N01 | `passos_silver.aluno_ano` | IAN segue a regra oficial da defasagem (>= 0: 10 · -1 ou -2: 5 · menor que -2: 2,5) | **OK** | 0 | 0 | Linhas verificadas: 4091. A regra bate nos quatro anos, inclusive em 2025. |
| N02 | `passos_silver.aluno_ano` | Defasagem informada = fase menos fase ideal | **Alerta** | 36 | 0 | Linhas em que a defasagem da planilha difere da conta: 34 são de 2025 com fase ideal igual à Casa Mágica, onde a planilha calcula a defasagem pela idade. Em 36 delas a planilha indica aluno em fase (IAN 10). Mantém-se o valor da planilha. |
| N03-2023 | `passos_silver.aluno_ano` | INDE de 2023 reproduzido pela fórmula padrão (diferença menor que 0,05) | **OK** | 100.0% | 100% | Alunos avaliados fora da Casa Mágica: 931. Confirma pesos e que o IAA zero entrou na conta como zero. |
| N03-2024 | `passos_silver.aluno_ano` | INDE de 2024 reproduzido pela fórmula padrão (diferença menor que 0,05) | **OK** | 100.0% | 100% | Alunos avaliados fora da Casa Mágica: 1054. Confirma pesos e que o IAA zero entrou na conta como zero. |
| N03-2025 | `passos_silver.aluno_ano` | INDE de 2025 reproduzido pela fórmula padrão (diferença menor que 0,05) | **OK** | 100.0% | 100% | Alunos avaliados fora da Casa Mágica: 1031. Confirma pesos e que o IAA zero entrou na conta como zero. |
| N04 | `passos_silver.aluno_ano` | INDE da Casa Mágica (2025) reproduzido pela fórmula padrão | **Alerta** | 0.0% | não se aplica | Alunos: 30. A Casa Mágica usa fórmula própria com ITP e OE, que não estão na planilha. O INDE desses alunos é mantido como informado. |
| N05 | `passos_silver.aluno_ano` | INDE de 2022 não pode ser conferido pela fórmula | **Alerta** | IPP ausente | não se aplica | A aba de 2022 não traz o IPP. O IPP implícito na fórmula fica entre 0 e 10 em 100.0% dos alunos, o que é coerente com a fórmula padrão. |
| N06-2022 | `passos_silver.aluno_ano` | Pedra de 2022 coerente com os cortes 6, 7 e 8 do INDE | **Alerta** | 97.4% | 100% | Os documentos de metodologia citam outras faixas (média e desvio-padrão do ano). Em 2022 a planilha usou 6,02, 7,04 e 8,05. A Pedra da planilha é sempre mantida. |
| N06-2023 | `passos_silver.aluno_ano` | Pedra de 2023 coerente com os cortes 6, 7 e 8 do INDE | **OK** | 100.0% | 100% | Os documentos de metodologia citam outras faixas (média e desvio-padrão do ano). Em 2022 a planilha usou 6,02, 7,04 e 8,05. A Pedra da planilha é sempre mantida. |
| N06-2024 | `passos_silver.aluno_ano` | Pedra de 2024 coerente com os cortes 6, 7 e 8 do INDE | **OK** | 100.0% | 100% | Os documentos de metodologia citam outras faixas (média e desvio-padrão do ano). Em 2022 a planilha usou 6,02, 7,04 e 8,05. A Pedra da planilha é sempre mantida. |
| N06-2025 | `passos_silver.aluno_ano` | Pedra de 2025 coerente com os cortes 6, 7 e 8 do INDE | **OK** | 99.6% | 100% | Os documentos de metodologia citam outras faixas (média e desvio-padrão do ano). Em 2022 a planilha usou 6,02, 7,04 e 8,05. A Pedra da planilha é sempre mantida. |

## Vínculo entre anos

| Id | Tabela | O que é verificado | Resultado | Observado | Esperado | Detalhe |
|---|---|---|---|---|---|---|
| V01 | `passos_silver.depara_ra_2025` | Alunos de 2025 com INDE de 2024 informado que foram ligados ao RA histórico | **OK** | 754 | 754 | Chave: INDE de 2024 + data de nascimento, aceito apenas quando há um único candidato na aba de 2024. |
| V02 | `passos_silver.depara_ra_2025` | Conferência independente do vínculo: gênero e Pedra de 2024 (não usados na chave) coincidem | **OK** | 100.0% gênero · 100.0% Pedra · 99.7% ano de ingresso | 100% | O ano de ingresso pode divergir porque as abas de 2024 e 2025 o truncam em 2021. |
| V03 | `passos_silver.aluno_ano` | RA de 2025 usado como chave entre anos (erro que o de-para evita) | **Alerta** | 6.3% | acima de 98% | Percentual de RAs iguais em 2024 e 2025 com o mesmo ano de nascimento (621 RAs em comum). Entre 2022, 2023 e 2024 esse percentual passa de 98%. Prova de que o RA de 2025 foi renumerado. |
| V04 | `passos_silver.aluno_ano` | Veteranos de 2025 (ingresso antes de 2025) sem vínculo com o histórico | **Alerta** | 13 | 0 | A aba de 2025 não traz INDE nem Pedra de anos anteriores para esses alunos. São tratados como alunos sem histórico avaliado. |
| V05 | `passos_silver.depara_ra_2025` | Alunos duplicados na aba de 2025 | **Alerta** | 1 | 0 | RAs de 2025 que apontam para um aluno já vinculado: RA-536. O primeiro registro foi mantido. |

## Completude

| Id | Tabela | O que é verificado | Resultado | Observado | Esperado | Detalhe |
|---|---|---|---|---|---|---|
| P01-2022 | `passos_gold.fato_aluno_ano` | Alunos de 2022 sem INDE (não avaliados) | **OK** | 0 | 0 | De 860 alunos. Fases harmonizadas dos não avaliados: nenhuma. |
| P01-2023 | `passos_gold.fato_aluno_ano` | Alunos de 2023 sem INDE (não avaliados) | **Alerta** | 83 | 0 | De 1014 alunos. Fases harmonizadas dos não avaliados: Fase 2, Fase 4, Fase 7, Fase 8 (universitários). |
| P01-2024 | `passos_gold.fato_aluno_ano` | Alunos de 2024 sem INDE (não avaliados) | **Alerta** | 102 | 0 | De 1156 alunos. Fases harmonizadas dos não avaliados: Fase 8 (universitários), Fase 9 (formados). |
| P01-2025 | `passos_gold.fato_aluno_ano` | Alunos de 2025 sem INDE (não avaliados) | **OK** | 0 | 0 | De 1061 alunos. Fases harmonizadas dos não avaliados: nenhuma. |
| P02-2022 | `passos_gold.fato_aluno_ano` | Alunos avaliados de 2022 que não responderam a autoavaliação (IAA zero na origem) | **OK** | 39 (4.5%) | menos de 5% | O INDE oficial contou zero para esses alunos, o que reduz o índice em cerca de 0,9 ponto. Na Gold o IAA deles fica nulo. |
| P02-2023 | `passos_gold.fato_aluno_ano` | Alunos avaliados de 2023 que não responderam a autoavaliação (IAA zero na origem) | **Alerta** | 186 (20.0%) | menos de 5% | O INDE oficial contou zero para esses alunos, o que reduz o índice em cerca de 0,9 ponto. Na Gold o IAA deles fica nulo. |
| P02-2024 | `passos_gold.fato_aluno_ano` | Alunos avaliados de 2024 que não responderam a autoavaliação (IAA zero na origem) | **OK** | 20 (1.9%) | menos de 5% | O INDE oficial contou zero para esses alunos, o que reduz o índice em cerca de 0,9 ponto. Na Gold o IAA deles fica nulo. |
| P02-2025 | `passos_gold.fato_aluno_ano` | Alunos avaliados de 2025 que não responderam a autoavaliação (IAA zero na origem) | **OK** | 10 (0.9%) | menos de 5% | O INDE oficial contou zero para esses alunos, o que reduz o índice em cerca de 0,9 ponto. Na Gold o IAA deles fica nulo. |
| P03 | `passos_gold.fato_aluno_ano` | IPP disponível em 2022 | **Alerta** | 0 de 860 | todos | A aba de 2022 não tem a coluna IPP. Análises com IPP usam 2023 a 2025. |

## Correções aplicadas

| Id | Tabela | O que é verificado | Resultado | Observado | Esperado | Detalhe |
|---|---|---|---|---|---|---|
| X01 | `passos_silver.pede_padronizado` | Datas de nascimento de 2023 com dia e mês trocados, corrigidas | **Alerta** | 399 | 0 | Validação com a aba de 2024 (mesmo RA): 98.0% das datas corrigidas coincidem (antes da correção: 6,6%). |
| X02 | `passos_silver.pede_padronizado` | Idades de 2023 que vieram como data e foram recalculadas | **Alerta** | 399 | 0 | Idade recalculada como 2023 menos o ano de nascimento. |
| X03 | `passos_silver.pede_padronizado` | Notas acima de 10 limitadas a 10 | **Alerta** | 148 | 0 | IAA de 10,002 em 2024 e IPV de 10,01 em 2023: arredondamento na origem. |
| X04 | `passos_gold.dim_aluno` | Alunos com ano de ingresso possivelmente anterior ao informado | **Alerta** | 33 | 0 | As abas de 2024 e 2025 registram 2021 para quem entrou em 2021 ou antes. Afeta alunos que só aparecem a partir de 2024. |
| X05 | `passos_gold.dim_aluno` | Alunos com gênero diferente entre as abas | **Alerta** | 12 | 0 | Vale o gênero da aba mais recente. |
