# Passos Mágicos · PEDE 2022 a 2025 no Databricks

Projeto do **Datathon da Fase 5 da Pós-Tech em Data Analytics (FIAP)**, com dados da Associação Passos Mágicos.

A solução organiza quatro anos da base PEDE em uma camada analítica no Databricks, responde às 11 perguntas de negócio do desafio e entrega um **dashboard AI/BI executivo** e um **agente Genie** que funciona como analista de dados conversacional, validado contra SQL de referência.

**Integrantes:** Elias Italo Bernardi Neto · Gabriela Jorge Vieira · Leonardo Galindo da Silva · Nicoly Melhado Maia

## Entregas

| # | Entrega | Onde está |
|---|---|---|
| 1 | Código de ingestão, preparação e análise | [`notebooks/`](notebooks) e [decisões técnicas](docs/decisoes_tecnicas.md) |
| 2 | Camada analítica no Databricks | Unity Catalog, esquemas `passos_bronze`, `passos_silver` e `passos_gold` · [dicionário de dados](docs/dicionario_de_dados.md) · [qualidade dos dados](docs/qualidade_dos_dados.md) |
| 3 | Dashboard AI/BI executivo | [Painel publicado](https://dbc-8d611db2-6812.cloud.databricks.com/dashboardsv3/01f1ff5fde201a018b714a88c928d39a/published) · [definição](dashboards/painel_executivo.lvdash.json) · [imagens](docs/evidencias) |
| 4 | Genie configurado | [Agente Genie](https://dbc-8d611db2-6812.cloud.databricks.com/genie/rooms/01f1ff5f9d9c1b6da450aec6e55540b9) · [contexto semântico e perguntas sugeridas](genie/contexto_semantico.md) · [configuração completa](genie/espaco_genie.json) |
| 5 | Validação do Genie | [Validação e análise das divergências](docs/validacao_genie.md) (15 perguntas: 12 iguais na 1ª rodada, 15 na 2ª) · [perguntas e SQL de referência](genie/perguntas_de_validacao.md) |
| 6 | Apresentação gerencial | [PDF](apresentacao/Passos_Magicos_PEDE_apresentacao.pdf) · [PowerPoint](apresentacao/Passos_Magicos_PEDE_apresentacao.pptx) |
| 7 | Vídeo de demonstração | Link em [`entrega/links_entrega.txt`](entrega/links_entrega.txt) · [roteiro](docs/roteiro_video.md) |

As respostas às 11 perguntas, com os resultados e a leitura de cada um, estão em [docs/respostas_perguntas_de_negocio.md](docs/respostas_perguntas_de_negocio.md).

> O dashboard e o Genie ficam em um workspace Databricks Free Edition. Para abrir os links é preciso ter acesso a esse workspace. As definições, as imagens e as tabelas de validação deste repositório permitem conferir tudo sem esse acesso, e recriar os dois em outro workspace.

## O que os dados mostram

1. **O atraso escolar diminui de verdade.** Na régua comparável entre anos, os alunos avaliados em fase passam de 30,1% (2022) para 66,5% (2025). Os mesmos 753 alunos avaliados em 2024 e 2025 vão de 53,9% para 67,2%.
2. **A fotografia melhora, o filme não.** A parcela em Topázio dobra, de 15,1% para 32,0%. Mas o INDE dos mesmos alunos não sobe de um ano para o outro (−0,02, −0,05 e −0,22). A média melhora, em boa parte, porque a permanência depende da nota: 86,3% dos alunos em Topázio voltam no ano seguinte, contra 44,4% dos alunos em Quartzo.
3. **O desempenho cai nas fases iniciais.** O IDA dos mesmos alunos caiu 0,48 e depois 0,56 ponto. Em 2025 a queda se concentra em quem vinha do Alfa e das Fases 1 e 2, e em quem avançou de fase. O engajamento desses alunos subiu.
4. **Engajamento é o melhor sinal de alerta.** Alunos com IEG de 9 a 10 têm 85,2% de permanência no ano seguinte. Com IEG abaixo de 7, 45,4%.
5. **A autoavaliação não acompanha a nota**, e questionário em branco entra como zero no INDE. Em 2023, 155 de 186 alunos nessa situação mudariam de Pedra.
6. **Há uma lista pronta para agir.** Uma regra de pontos coloca 207 alunos em prioridade Alta em 2025. No teste com 2024, 50,0% dos alunos dessa faixa não voltaram no ano seguinte, contra 15,5% dos de prioridade Baixa.

Três cuidados com a base mudam esses números se forem ignorados: o **RA foi renumerado em 2025**, as **fases foram reorganizadas em 2025** e o **IAA igual a zero é questionário não respondido**. Os três estão tratados e explicados nas [decisões técnicas](docs/decisoes_tecnicas.md).

## Como ficou

Página 1 do dashboard publicado, com os filtros globais à esquerda e o botão do Genie embaixo:

![Dashboard, página Visão geral](docs/evidencias/dashboard_1_visao_geral.jpg)

Página 3, com a prioridade de acompanhamento por fase e o teste da regra:

![Dashboard, página Onde agir](docs/evidencias/dashboard_3_onde_agir.jpg)

Página 4, que compara os mesmos alunos de um ano para o outro:

![Dashboard, página Efetividade](docs/evidencias/dashboard_4_efetividade.jpg)

As demais páginas e a execução do pipeline estão em [`docs/evidencias`](docs/evidencias).

## Arquitetura

```mermaid
flowchart LR
    A["Planilha PEDE<br/>(repositório FIAP, commit fixo)"] --> B["Bronze"]
    B --> C["Silver"]
    C --> D["Gold"]
    D --> E["Qualidade<br/>40 verificações"]
    D --> F["Unity Catalog<br/>comentários, chaves, metric view"]
    F --> G["Agente Genie"]
    F --> H["Dashboard AI/BI"]
    G <--> H
    G --> I["Validação<br/>Genie x SQL de referência"]
```

| Notebook | O que faz |
|---|---|
| [`00_executar_pipeline`](notebooks/00_executar_pipeline.py) | Roda tudo na ordem, do arquivo de origem ao dashboard publicado e ao Genie validado |
| [`01_bronze_ingestao`](notebooks/01_bronze_ingestao.py) | Baixa a planilha da origem oficial, confere o hash e grava as 4 abas como vieram |
| [`02_silver_harmonizacao`](notebooks/02_silver_harmonizacao.sql) | Um esquema para os 4 anos, aluno identificado entre anos, fases e defasagem comparáveis |
| [`03_gold_camada_analitica`](notebooks/03_gold_camada_analitica.sql) | Dimensões e fatos prontos para análise, com a regra de prioridade de acompanhamento |
| [`04_qualidade_dados`](notebooks/04_qualidade_dados.sql) | 40 verificações de qualidade gravadas em tabela |
| [`05_semantica_unity_catalog`](notebooks/05_semantica_unity_catalog.py) | Comentários, chaves, tags, dicionário de dados e a metric view `metricas_pede` |
| [`06_respostas_perguntas_negocio`](notebooks/06_respostas_perguntas_negocio.sql) | As 11 perguntas respondidas em SQL, com a leitura de cada resultado |
| [`07_modelo_risco`](notebooks/07_modelo_risco.py) | Estudo de viabilidade do modelo preditivo de risco |
| [`08_genie_agente`](notebooks/08_genie_agente.py) | Cria o agente Genie: contexto, métricas, exemplos, perguntas sugeridas e de validação |
| [`09_dashboard_aibi`](notebooks/09_dashboard_aibi.py) | Cria e publica o dashboard e o liga ao agente Genie |
| [`10_validacao_genie`](notebooks/10_validacao_genie.py) | Compara as respostas do Genie com SQL de referência e registra explorações encadeadas |

O dashboard e o agente Genie são **criados por código**, pela API do Databricks. Quem roda o pipeline em outro workspace obtém o mesmo painel e o mesmo agente.

## Como reproduzir

### No Databricks Free Edition

1. No workspace, vá em **Workspace > Create > Git folder** e informe o endereço deste repositório.
2. Abra `notebooks/00_executar_pipeline` e clique em **Run all**. Leva cerca de 20 minutos em computação serverless.
3. No fim, a última célula mostra o resultado das verificações de qualidade e os endereços do dashboard e do agente Genie criados no seu workspace.

O notebook 01 baixa a planilha do [repositório oficial do curso](https://github.com/FIAP/Pos_Tech_DTAT/tree/main/Fase%205/Datathon), em um commit fixo, e confere o SHA-256. Se o download estiver bloqueado, veja [`data/raw/README.md`](data/raw/README.md).

Os notebooks usam o catálogo `workspace`, que é o padrão do Free Edition. Os notebooks em Python aceitam outro catálogo pelo parâmetro `catalogo`; nos notebooks em SQL, troque a primeira célula (`USE CATALOG`).

### Na sua máquina, sem Databricks

O teste local roda os mesmos arquivos de notebook em um Spark local. Serve para validar mudanças sem gastar a cota do Free Edition. Precisa de Python 3.10 ou mais novo e Java 17 ou 21.

```bash
pip install -r requirements-local.txt
python tests/run_local.py --exportar .local/export   # pipeline 01 a 07 + conferência das definições do Genie e do dashboard (cerca de 1 minuto)
python tests/conferir_com_origem.py                  # recalcula 28 números direto da planilha e compara com a camada Gold
python tests/gerar_documentacao.py                   # regenera os documentos derivados do código
```

O que não roda localmente: a aplicação dos comentários no Unity Catalog (notebook 05) e as chamadas à API do Genie e dos dashboards (parte final dos notebooks 08 e 09, e o notebook 10).

## Como os resultados foram conferidos

| Conferência | O que garante | Resultado |
|---|---|---|
| 40 verificações de qualidade (notebook 04) | Nenhuma linha perdida ou duplicada, chaves únicas, valores dentro da escala, INDE e Pedras de 2023 a 2025 reproduzidos pela regra oficial | 24 OK, 16 alertas documentados, 0 falhas |
| Recontagem independente (`tests/conferir_com_origem.py`) | Alunos, INDE, IDA, IEG e Pedras recalculados da planilha, sem usar o pipeline | 28 de 28 números conferem |
| Consultas do painel e do Genie (notebooks 08 e 09) | Toda consulta roda antes de publicar, e todo campo usado no painel existe | 10 conjuntos de dados e 48 componentes do painel, 8 consultas de exemplo e 15 de referência do Genie, sem erro |
| Validação do Genie (notebook 10) | Resposta do agente igual à do SQL de referência, linha a linha | 15 de 15 na 2ª rodada |

Os 16 alertas são características da base que o usuário precisa conhecer, e não erros do pipeline: a mudança do RA em 2025, os cortes das Pedras de 2022, alunos sem INDE, a autoavaliação em branco de 2023 e correções de digitação. Cada um está explicado em [qualidade dos dados](docs/qualidade_dos_dados.md).

## Estrutura do repositório

```
notebooks/      pipeline completo, do arquivo de origem ao Genie validado (00 a 10)
dashboards/     definição do dashboard AI/BI (.lvdash.json), gerada pelo notebook 09
genie/          configuração do agente, contexto semântico, perguntas de validação e SQL de referência
docs/           decisões técnicas, dicionário de dados, qualidade, respostas às 11 perguntas,
                validação do Genie, roteiro do vídeo e imagens de evidência
apresentacao/   apresentação gerencial em PowerPoint e PDF
entrega/        arquivo TXT com os links da entrega
tests/          execução local do pipeline, conferência com a planilha de origem e geração da documentação
data/raw/       instruções sobre o dado de origem (a planilha não é versionada)
```

## Dados e privacidade

* A base PEDE usada é a disponibilizada pela FIAP para o Datathon, já pseudonimizada (RA no lugar do nome do aluno).
* Os nomes de avaliadores presentes na aba de 2025 são trocados por um código na primeira camada e não chegam às tabelas de análise.
* A planilha não é versionada aqui: o pipeline a busca na origem oficial.

## Limites

* Não há grupo de comparação fora do programa: os resultados mostram associações e trajetórias, não o efeito causal da Passos Mágicos.
* "Não voltar no ano seguinte" é o aluno não aparecer na base. A planilha não registra o motivo da saída.
* Os instrumentos mudaram ao longo dos anos (cortes das Pedras em 2022, IPS e autoavaliação em 2023, fases em 2025).
* A defasagem de 2025 na escala anterior é uma estimativa do projeto, feita com a tabela oficial de correspondência de fases.

Mais detalhes em [decisões técnicas](docs/decisoes_tecnicas.md) e em [qualidade dos dados](docs/qualidade_dos_dados.md).
