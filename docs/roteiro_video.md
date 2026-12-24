# Roteiro do vídeo de demonstração (até 5 minutos)

O enunciado pede um vídeo de até cinco minutos, com pelo menos um integrante do grupo. Este roteiro soma **4 min 50 s**. As falas são sugestões: adaptem ao jeito de cada um, mas mantenham os números.

## Visão geral

| Bloco | Tempo | Duração | Tela | Quem fala (sugestão) | Assunto |
|---|---|---|---|---|---|
| 1 | 0:00 a 0:25 | 25 s | Câmera, ou capa da apresentação com a câmera no canto | Elias | Abertura |
| 2 | 0:25 a 1:05 | 40 s | Databricks, Catalog Explorer, tabela `fato_aluno_ano` | Elias | Camada de dados e os três cuidados |
| 3 | 1:05 a 2:20 | 75 s | Dashboard, páginas 1, 2, 4 e 3 | Gabriela | O que aconteceu, por quê e onde agir |
| 4 | 2:20 a 4:15 | 115 s | Agente Genie | Leonardo | Contexto, exploração e validação |
| 5 | 4:15 a 4:50 | 35 s | Apresentação, slide 11, e depois a câmera | Nicoly | Recomendações, limite e encerramento |

A divisão por pessoa é só uma sugestão. Se um integrante gravar tudo, o roteiro continua valendo.

## Antes de gravar

1. Abram quatro abas, já carregadas e nesta ordem:
   * Catalog Explorer em `workspace` > `passos_gold` > `fato_aluno_ano`;
   * o dashboard publicado, na página **1. Visão geral**;
   * o agente Genie **Passos Mágicos · Analista de dados PEDE** (menu Genie Agents);
   * a apresentação em PDF, no slide 11 (Recomendações).
2. O SQL warehouse desliga depois de alguns minutos sem uso. Abram o dashboard um minuto antes de gravar, para ele já estar ligado.
3. **Deixem a conversa do Genie pronta.** Na tela do agente, o seletor ao lado da caixa de pergunta fica em **Agent**: cada resposta leva de 30 segundos a 1 minuto e vem com gráfico e texto. Três perguntas ao vivo não cabem no tempo. Antes de gravar, façam as três perguntas do bloco 4 em uma conversa só e confiram os números com os do roteiro. Na gravação, rolem a conversa e narrem.
4. Gravem a tela com a câmera no canto (Loom, OBS, Zoom ou Teams fazem isso). Quem fala precisa aparecer pelo menos na abertura e no encerramento.
5. Ensaiem uma vez com cronômetro. Se passar de 5 minutos, cortem primeiro a página 2 do dashboard (bloco 3).

## Bloco 1 · Abertura · 0:00 a 0:25 · Elias

**Tela:** câmera, ou a capa da apresentação com a câmera no canto.

> "Olá, somos o grupo formado por Elias, Gabriela, Leonardo e Nicoly, da Pós-Tech em Data Analytics da FIAP. Este é o nosso projeto do Datathon com a Associação Passos Mágicos. Organizamos quatro anos da base PEDE no Databricks e entregamos um painel executivo e um analista de dados conversacional, o Genie, testado contra SQL de referência."

## Bloco 2 · Camada de dados · 0:25 a 1:05 · Elias

**Tela:** Catalog Explorer, tabela `fato_aluno_ano`. Mostrem a descrição da tabela e rolem a lista de colunas com os comentários.

> "Tudo roda no Databricks Free Edition. A planilha passa por três camadas, Bronze, Silver e Gold, e cada coluna da camada final tem descrição no Unity Catalog. É daí que o Genie tira o significado dos dados."

> "Três cuidados mudam os resultados. O RA foi renumerado em 2025: cruzando pelo RA, só 6% das pessoas batem. As fases foram reorganizadas em 2025, e a régua de defasagem ficou mais exigente. E o IAA igual a zero é questionário em branco, não nota. Quarenta verificações de qualidade conferem isso a cada execução."

## Bloco 3 · Dashboard · 1:05 a 2:20 · Gabriela

**Tela: página 1, Visão geral (25 s).** Passem o mouse pelos números do topo e desçam até o gráfico "Alunos em fase: régua oficial e régua comparável".

> "O painel conta a história em cinco páginas. Em 2025 são 1.061 alunos, com INDE médio de 7,38 e 66,5% dos alunos em fase na régua comparável. Este gráfico mostra o efeito da mudança de 2025: pela régua oficial o percentual cai, pela régua comparável ele continua subindo."

**Tela: página 2, Por quê (15 s).** Mostrem os três gráficos do topo.

> "O que mais explica o resultado é o engajamento. Alunos com engajamento de 9 a 10 têm 85% de permanência no ano seguinte. Com engajamento abaixo de 7, são 45%."

**Tela: página 4, Efetividade (15 s).** Mostrem os dois gráficos do topo.

> "Quando olhamos os mesmos alunos de um ano para o outro, o INDE não sobe. A fotografia melhora porque saem mais alunos de nota baixa. A evolução real está na recuperação do atraso escolar."

**Tela: página 3, Onde agir (20 s).** No filtro **Fase (escala comparável)**, escolham Fase 2 e desçam até a lista de acompanhamento.

> "E aqui está onde agir. Uma regra de pontos coloca 207 alunos em prioridade alta. No teste com 2024, metade dos alunos dessa faixa não voltou no ano seguinte. A lista sai pronta por fase, com o motivo de cada aluno."

## Bloco 4 · Genie · 2:20 a 4:15 · Leonardo

**Tela: configuração do agente (20 s).** Cliquem em **Configure**, no alto à direita, e rolem rapidamente as instruções e as consultas de exemplo.

> "O Genie não recebeu só as tabelas. Recebeu as regras do negócio: como comparar anos, sobre quem calcular percentuais e o que não dá para afirmar. Recebeu também métricas, consultas de exemplo e perguntas sugeridas. Tudo isso está em código no repositório."

**Tela: conversa com o Genie (60 s).** Rolem a conversa já pronta, parando em cada resposta. Em uma delas, cliquem em **Show code** para mostrar o SQL. As três perguntas, feitas em uma conversa só:

1. `O IDA médio caiu de 2024 para 2025. Olhando só os alunos avaliados nos dois anos, qual foi a variação média do IDA em cada fase de origem?`
2. `A variação do IDA foi diferente para quem avançou de fase e para quem continuou na mesma fase?`
3. `E o engajamento (IEG) desses mesmos alunos, também caiu de 2024 para 2025?`

> "O painel mostra que o desempenho caiu em 2025. Com o Genie vamos além. Primeira pergunta: em quais fases? A queda está no Alfa e nas Fases 1 e 2. Segunda: foi diferente para quem avançou de fase? Sim. Quem avançou perdeu 0,64 ponto, quem ficou perdeu 0,20. Terceira: o engajamento caiu? Não, subiu de 8,45 para 8,67. Então a hipótese não é desinteresse, é a passagem de fase nas séries iniciais. A recomendação é reforçar essa passagem."

**Tela: validação (35 s).** No agente, abram a aba **Benchmark** e fiquem em **Questions (15)**: são as perguntas de validação, cada uma com o SQL de referência. Como alternativa, mostrem a tabela `passos_gold.genie_validacao` no Catalog Explorer, aba Sample Data. A sub-aba Runs está vazia porque a validação rodou pela API e ficou gravada nessa tabela.

> "Para confiar no Genie, fizemos quinze perguntas pela API e comparamos cada resposta com um SQL de referência. Na primeira rodada, doze respostas iguais. Uma divergência era erro do Genie, que calculou 100% de alunos em Topázio. Outra mostrou que o erro era nosso: a referência contava universitários sem INDE. Corrigimos a definição em toda a camada e rodamos de novo: quinze de quinze."

## Bloco 5 · Recomendações e encerramento · 4:15 a 4:50 · Nicoly

**Tela: apresentação, slide 11 (25 s).**

> "Três recomendações para começar já: usar a lista de 207 alunos, tratar autoavaliação em branco como dado ausente e manter um identificador único do aluno entre as edições do PEDE. E um limite importante: os dados mostram associações e trajetórias. Sem grupo de comparação, não medem sozinhos o efeito do programa."

**Tela: câmera (10 s).**

> "O código, a documentação, a apresentação e os links do painel e do Genie estão no repositório do GitHub. Obrigado!"

---

## Se algo sair diferente na gravação

* **A resposta do Genie veio com outros números.** O agente pode escrever o SQL de outro jeito a cada vez. Confiram com os números do roteiro. Se não baterem, refaçam a pergunta em uma conversa nova.
* **O dashboard está carregando.** O warehouse estava desligado. Esperem os gráficos aparecerem e recomecem o bloco.
* **Passou de 5 minutos.** Cortem a página 2 do dashboard e, se ainda faltar, a tela de configuração do agente. Não cortem a conversa nem a validação do Genie: é o diferencial obrigatório e vale 20% da nota.
