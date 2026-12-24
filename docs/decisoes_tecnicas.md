# Decisões técnicas

Este documento explica **por que** o projeto foi construído deste jeito. O **como** está nos notebooks, que trazem a explicação de cada passo.

## 1. Arquitetura

```mermaid
flowchart LR
    A["Planilha PEDE<br/>(repositório FIAP, commit fixo)"] --> B["Bronze<br/>4 tabelas, tudo como texto"]
    B --> C["Silver<br/>um esquema, um aluno,<br/>fases comparáveis"]
    C --> D["Gold<br/>fatos, dimensões,<br/>regra de prioridade"]
    D --> E["Qualidade<br/>40 verificações"]
    D --> F["Semântica no Unity Catalog<br/>comentários, chaves, metric view"]
    F --> G["Agente Genie<br/>contexto, métricas, exemplos"]
    F --> H["Dashboard AI/BI<br/>5 páginas, filtros globais"]
    G <--> H
    G --> I["Validação<br/>Genie x SQL de referência"]
    H --> J["Decisão"]
    G --> J
```

Tudo roda no **Databricks Free Edition**, em computação serverless, com dados no **Unity Catalog** (catálogo `workspace`, esquemas `passos_bronze`, `passos_silver` e `passos_gold`).

| Notebook | Camada | Linguagem | Por que esta linguagem |
|---|---|---|---|
| `01_bronze_ingestao` | Bronze | Python | Leitura de Excel e cálculo de hash não existem em SQL |
| `02_silver_harmonizacao` | Silver | SQL | As regras de limpeza ficam legíveis para quem não programa |
| `03_gold_camada_analitica` | Gold | SQL | Idem; é a camada que o negócio audita |
| `04_qualidade_dados` | Gold | SQL | Cada verificação é uma consulta que qualquer analista entende |
| `05_semantica_unity_catalog` | Gold | Python | Um dicionário único gera comentários, chaves e a tabela de dicionário |
| `06_respostas_perguntas_negocio` | Análise | SQL | As 11 respostas ficam reproduzíveis e viram exemplos para o Genie |
| `07_modelo_risco` | Análise | Python | scikit-learn |
| `08_genie_agente` | Consumo | Python | API do Genie |
| `09_dashboard_aibi` | Consumo | Python | API dos dashboards AI/BI |
| `10_validacao_genie` | Validação | Python | API de conversas do Genie |

## 2. Decisões que mais afetam os números

Três características da planilha mudam o resultado das análises se forem ignoradas. As três foram descobertas na exploração, não estão no dicionário de dados da base, e cada uma tem uma verificação de qualidade própria.

### 2.1 O RA foi renumerado em 2025

* **O que encontramos.** Nas abas de 2022 a 2024, o RA identifica a mesma pessoa (ano de nascimento igual em mais de 98% dos RAs em comum). Na aba de 2025 a numeração recomeça: o cruzamento por RA entre 2025 e os outros anos junta a pessoa certa em cerca de 6% dos casos.
* **O que fizemos.** A aba de 2025 traz o INDE de 2024 dos veteranos. Esse valor, junto com a data de nascimento, identifica o aluno na aba de 2024. O vínculo só é aceito quando há um único candidato. Gênero, Pedra de 2024 e ano de ingresso ficam fora da chave e servem de conferência independente: coincidem em 100%, 100% e 99,7% dos vínculos.
* **Resultado.** Os 754 alunos de 2025 com histórico foram ligados ao RA original, e a coluna `id_aluno` passou a ser a chave estável do projeto.
* **Por que importa.** Cruzando pelo RA, a variação média do INDE dos veteranos de 2024 para 2025 parece ser +0,01. Com o vínculo correto, é −0,22.
* **Alternativa descartada.** Tratar 2025 como uma base separada, sem ligação com os anos anteriores. Perderíamos a transição mais recente, que é a mais útil para a gestão.

### 2.2 As fases foram reorganizadas em 2025

* **O que encontramos.** Até 2024 havia as fases Alfa e 1 a 8. Em 2025 passou a haver uma fase por ano escolar (Alfa e 1 a 13). A régua de defasagem ficou mais exigente: o percentual de alunos avaliados "em fase" cai de 49,3% para 41,8% sem que os alunos tenham mudado.
* **O que fizemos.** Criamos `fase_harmonizada` e `defasagem_harmonizada`, na escala usada até 2024. A fase do aluno segue a tabela oficial de correspondência do documento *PEDE – Pontos importantes 2025*. A fase ideal segue o ano escolar do rótulo.
* **Resultado.** Na régua comparável, o percentual em fase vai de 49,3% para 66,5%. Para os mesmos 753 alunos avaliados em 2024 e 2025, vai de 53,9% para 67,2%.
* **Cuidado.** Para 2025, a defasagem harmonizada é uma estimativa. As colunas oficiais continuam na tabela, com outro nome, e o dashboard mostra as duas réguas lado a lado.

### 2.3 IAA igual a zero é questionário não respondido

* **O que encontramos.** Pela tabela oficial de pontuação, a menor nota possível de um questionário de autoavaliação respondido é 2,5. Há 255 alunos avaliados com IAA igual a zero, 186 deles em 2023.
* **O que fizemos.** Na Gold, o `iaa` fica nulo nesses casos e `autoavaliacao_respondida` fica falso. O INDE oficial não foi recalculado: a Pedra da planilha é sempre mantida.
* **Por que importa.** O INDE oficial contou esses zeros. Em 2023, recalculando com a média de quem respondeu, 155 dos 186 alunos mudariam de Pedra. É uma recomendação do projeto, não uma correção silenciosa.

### 2.4 Outras correções, todas marcadas

| Problema na planilha | Tratamento | Evidência |
|---|---|---|
| Em 2023, 399 datas de nascimento com dia e mês trocados e idade gravada como data | Data reconstruída; idade recalculada | Coincidência com a aba de 2024 sobe de 6,6% para 98,0% |
| `INDE 2024` com a palavra `INCLUIR` | Vira nulo; o aluno fica como "sem INDE (marcado INCLUIR na origem)" | 38 linhas |
| Notas acima de 10 (IAA 10,002 e IPV 10,01) | Limitadas a 10 | 148 linhas |
| Ano de ingresso truncado em 2021 nas abas de 2024 e 2025 | Vale o menor ano informado para o aluno | 33 alunos sinalizados |
| Mesmo aluno em duas linhas da aba de 2025 | Mantida a primeira; a outra fica marcada | 1 caso |
| Nomes reais de avaliadores na aba de 2025 | Trocados por um código já na Bronze | Minimização de dados (LGPD) |

Nada é apagado: os valores originais continuam na Bronze, e cada ajuste deixa uma marca na Silver.

## 3. Modelagem da camada Gold

* **Poucas tabelas, largas e descritas.** O Genie e o dashboard acertam mais quando não precisam juntar muitas tabelas. A tabela principal, `fato_aluno_ano`, já traz variações em relação ao ano anterior e a permanência no ano seguinte.
* **Uma tabela de transições pronta.** `fato_transicao_anual` tem uma linha por aluno e par de anos seguidos. Perguntas sobre "os mesmos alunos" não exigem cruzar a tabela principal com ela mesma, que é onde os erros de SQL costumam aparecer.
* **Indicadores nulos para quem não foi avaliado.** Universitários e formados de 2023 e 2024 estão na planilha sem INDE. Continuam contando como alunos, mas não entram nas médias.
* **Categorias ordenáveis.** Valores como `1. Abaixo de 7` e `1. Alta` trazem a ordem no próprio texto, para que gráficos e respostas do Genie saiam ordenados sem configuração.
* **Chaves informativas.** Chaves primárias e estrangeiras declaradas no Unity Catalog documentam o modelo e ajudam o Genie a escolher as junções.

## 4. Semântica: um lugar só para cada definição

| O quê | Onde fica | Quem usa |
|---|---|---|
| Significado de tabelas e colunas | Dicionário do notebook 05 → comentários no Unity Catalog → `passos_gold.dicionario_dados` → `docs/dicionario_de_dados.md` | Genie, Catalog Explorer, pessoas |
| Regra de cálculo das métricas | Metric view `passos_gold.metricas_pede` e medidas do agente Genie (mesmas fórmulas) | Genie, SQL, dashboard |
| Regras de negócio e limites de interpretação | Instruções do agente (notebook 08) → `genie/contexto_semantico.md` | Genie, pessoas |
| Padrões de consulta | Consultas de exemplo do agente (notebook 08) | Genie |

O notebook 05 **falha** se alguma coluna da Gold ficar sem descrição. Os documentos em `docs/` e `genie/` são gerados a partir do código (`tests/gerar_documentacao.py`), para não ficarem diferentes dele.

## 5. Dashboard e Genie como código

O dashboard e o agente Genie são criados pela API a partir dos notebooks 08 e 09, e não montados à mão na interface.

* **Reprodutibilidade.** Quem rodar o `00_executar_pipeline` em outro workspace obtém o mesmo painel e o mesmo agente.
* **Revisão.** Uma mudança em uma instrução do Genie ou em um gráfico aparece no histórico do Git.
* **Conferência antes de publicar.** O notebook 09 roda cada consulta do painel e confere se todos os campos usados nos gráficos existem. O notebook 08 roda todas as consultas de exemplo e de referência antes de criar o agente. Uma consulta de exemplo errada ensinaria o erro ao Genie.
* **Painel ligado ao agente.** O botão do Genie no dashboard abre o agente configurado pelo projeto, com o contexto de negócio, e não um agente genérico.

Os arquivos `dashboards/painel_executivo.lvdash.json` e `genie/espaco_genie.json` trazem as mesmas definições, para quem preferir importar pela interface.

## 6. Validação do Genie

O notebook 10 faz cada pergunta de validação ao agente pela API de conversas, guarda o SQL que o Genie escreveu e compara o resultado com o do SQL de referência. Cada execução é uma rodada, gravada em `passos_gold.genie_validacao`. A análise das divergências e dos ajustes feitos está em [validacao_genie.md](validacao_genie.md).

As perguntas foram escolhidas para testar as regras em que um agente erra com mais facilidade nesta base: régua de defasagem, percentual sobre avaliados, permanência só nas fases Alfa a 6 e evolução dos mesmos alunos.

* **Comparação linha a linha.** As colunas de categoria da referência viram a chave das linhas, e cada medida é conferida na linha certa. Comparar só a lista de valores de cada coluna deixaria passar o valor certo na categoria errada.
* **A validação também testa a referência.** Na 1ª rodada, 12 das 15 respostas ficaram iguais. Uma das três divergências mostrou que o erro era do SQL de referência, que contava alunos sem INDE no percentual em fase. A definição foi corrigida em toda a camada, e não só na pergunta.
* **Ajuste na causa.** Os ajustes foram uma instrução nova para o agente (não filtrar a categoria antes de calcular a participação dela), uma categoria explícita para o dado vazio na camada Gold e a correção das referências. Na 2ª rodada, as 15 respostas ficaram iguais.

## 7. Prioridade de acompanhamento: regra de pontos em vez de modelo

A pergunta 9 pede a identificação de alunos em risco. Testamos as duas formas.

| | Regra de pontos (adotada) | Regressão logística |
|---|---|---|
| Como funciona | 0 a 7 pontos por cinco sinais | Probabilidade estimada |
| AUC no teste (2024 → 2025), não voltou | 0,697 | 0,727 |
| Não voltaram, entre os 20% de maior risco | 53,2% | 54,7% |
| Quem consegue conferir | Qualquer pessoa, à mão | Quem conhece estatística |

O modelo ganha pouco. A regra é transparente e cada aluno recebe a lista dos sinais que o colocaram na prioridade. Adotamos a regra e mantivemos o modelo como segunda opinião (`passos_gold.risco_modelo_2025`). Gênero e tipo de escola ficaram fora das duas abordagens: a prioridade de acompanhamento não deve depender de atributos que o aluno não controla.

## 8. Qualidade e reprodutibilidade

* **Origem fixada.** A planilha é baixada do repositório oficial em um commit específico e conferida por SHA-256. Se o arquivo mudar, o notebook avisa.
* **40 verificações de qualidade** a cada execução, em sete grupos: reconciliação entre camadas, chaves, domínios, regras de negócio, vínculo entre anos, completude e correções aplicadas. O pipeline para se houver falha. Ver [qualidade_dos_dados.md](qualidade_dos_dados.md).
* **Conferência das fórmulas oficiais.** O INDE de 2023, 2024 e 2025 é reproduzido em 100% dos alunos a partir dos indicadores e pesos da metodologia (fora a Casa Mágica, que tem fórmula própria com indicadores que não estão na planilha; e 2022, que não tem o IPP). O IAN segue a regra da defasagem em 100% das linhas.
* **Teste local.** `tests/run_local.py` executa os mesmos arquivos de notebook em um Spark local e confere as definições do dashboard e do Genie. Serve para validar mudanças sem gastar a cota do Free Edition.
* **Execução de ponta a ponta.** `00_executar_pipeline` roda tudo na ordem.

## 9. Privacidade

* A base é pseudonimizada na origem (RA no lugar do nome).
* Os nomes de avaliadores presentes na aba de 2025 são trocados por um código na Bronze e não chegam à camada analítica.
* A planilha não é versionada neste repositório: o pipeline a busca na origem oficial.
* O agente Genie é instruído a não tentar identificar pessoas.

## 10. Limites do Databricks Free Edition e como lidamos com eles

| Limite | Como o projeto lida |
|---|---|
| Só computação serverless e um SQL warehouse pequeno | Tabelas pequenas (4 mil linhas na principal); consultas do painel leem a Gold diretamente |
| Cota diária de computação | Teste local antes de rodar no workspace; parâmetro para pular a validação do Genie |
| Sem acesso externo por token para automação | Dashboard e Genie são criados de dentro do próprio workspace, com a autenticação do notebook |
| Quem abre o painel ou o Genie precisa ter acesso ao workspace | O repositório traz as definições, as evidências e as tabelas de validação |

## 11. O que faríamos com mais tempo ou mais dados

* Registrar o **motivo da saída** de cada aluno. Hoje, sair da base e evadir são indistinguíveis.
* Manter um **identificador único do aluno** entre as edições do PEDE, para dispensar o vínculo por INDE e data de nascimento.
* Publicar o IAN de 2025 também pela régua anterior, no ano de transição.
* Reavaliar o modelo de risco quando houver mais anos de histórico.
* Agendar o pipeline como um job e ativar alertas para as verificações de qualidade.
