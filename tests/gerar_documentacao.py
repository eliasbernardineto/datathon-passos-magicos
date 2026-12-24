"""Gera os documentos que são derivados do código, para que nunca fiquem diferentes dele.

Uso (depois de `python tests/run_local.py --exportar .local/export`):
    python tests/gerar_documentacao.py

Gera:
    docs/dicionario_de_dados.md          a partir do dicionário do notebook 05 e da metric view
    docs/qualidade_dos_dados.md          a partir da tabela passos_gold.qualidade_dados (execução local)
    genie/contexto_semantico.md          a partir de genie/espaco_genie.json
    genie/perguntas_de_validacao.md      a partir de genie/resultados_de_referencia.json
    docs/respostas_perguntas_de_negocio.md   a partir do notebook 06 e dos resultados das consultas (execução local)
    docs/validacao_genie.md              a partir de genie/validacao_rodadas.json (registro extraído das tabelas de validação no Databricks)
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
AVISO = "> Documento gerado por `tests/gerar_documentacao.py`. Não edite à mão: altere o notebook de origem e gere de novo.\n"


def ler(caminho):
    with open(os.path.join(RAIZ, caminho), encoding="utf-8") as arquivo:
        return arquivo.read()


def gravar(caminho, texto):
    with open(os.path.join(RAIZ, caminho), "w", encoding="utf-8") as arquivo:
        arquivo.write(texto.rstrip() + "\n")
    print("gerado:", caminho)


def celula(texto):
    return str(texto).replace("|", "\\|").replace("\n", " ")


# --------------------------------------------------------------------------------------- dicionário de dados
def dicionario_de_dados():
    fonte = ler("notebooks/05_semantica_unity_catalog.py")
    bloco = next(c for c in fonte.split("# COMMAND ----------") if c.strip().startswith("DICIONARIO = {"))
    contexto: dict = {}
    exec(bloco, contexto)                      # só define o dicionário; não acessa o Spark
    dicionario = contexto["DICIONARIO"]

    partes = ["# Dicionário de dados da camada Gold\n", AVISO,
              "Os mesmos textos estão gravados como comentários no Unity Catalog (notebook 05) e na tabela `passos_gold.dicionario_dados`. "
              "É deles que o Genie tira o significado de cada coluna.\n",
              "| Tabela | Grão e uso | Colunas |", "|---|---|---|"]
    for tabela, definicao in dicionario.items():
        partes.append(f"| [`{tabela}`](#{tabela.replace('.', '').replace('_', '')}) | {celula(definicao['comentario'])} | {len(definicao['colunas'])} |")
    for tabela, definicao in dicionario.items():
        partes.append(f"\n## {tabela}\n<a id=\"{tabela.replace('.', '').replace('_', '')}\"></a>\n")
        partes.append(definicao["comentario"] + "\n")
        partes.append("**Chave primária:** " + ", ".join(f"`{c}`" for c in definicao.get("chave_primaria", [])) + "\n")
        partes += ["| Coluna | Significado |", "|---|---|"]
        partes += [f"| `{coluna}` | {celula(descricao)} |" for coluna, descricao in definicao["colunas"].items()]

    # metric view: dimensões e medidas (o YAML fica entre $$ ... $$ no notebook 05)
    yaml_view = re.search(r"AS \$\$\n(.*?)\n\$\$", fonte, flags=re.S).group(1)
    medidas = re.findall(r"- name: (\w+)\n\s+expr: (.+)\n\s+comment: \"(.+)\"", yaml_view.split("measures:")[1])
    dimensoes = re.findall(r"- name: (\w+)\n\s+expr: (.+)\n\s+comment: \"(.+)\"", yaml_view.split("measures:")[0])
    partes.append("\n## passos_gold.metricas_pede (metric view)\n")
    partes.append("Métricas oficiais do projeto, com a regra de cálculo em um só lugar. Consulta: `SELECT ano, MEASURE(inde_medio) FROM passos_gold.metricas_pede GROUP BY ano`.\n")
    partes += ["| Medida | Regra de cálculo | Significado |", "|---|---|---|"]
    partes += [f"| `{nome}` | `{celula(expr)}` | {celula(comentario)} |" for nome, expr, comentario in medidas]
    partes += ["\n| Dimensão | Significado |", "|---|---|"]
    partes += [f"| `{nome}` | {celula(comentario)} |" for nome, _, comentario in dimensoes]
    gravar("docs/dicionario_de_dados.md", "\n".join(partes))
    return sum(len(d["colunas"]) for d in dicionario.values()), len(medidas)


# --------------------------------------------------------------------------------------- qualidade dos dados
def qualidade_dos_dados(pasta_export):
    caminho = os.path.join(pasta_export, "passos_gold.qualidade_dados.csv")
    with open(caminho, encoding="utf-8") as arquivo:
        linhas = list(csv.DictReader(arquivo))
    ordem_grupos = ["Reconciliação", "Chaves", "Domínios", "Regras de negócio", "Vínculo entre anos", "Completude", "Correções aplicadas"]
    linhas.sort(key=lambda l: (ordem_grupos.index(l["grupo"]) if l["grupo"] in ordem_grupos else 99, l["id_verificacao"]))
    contagem = {r: sum(1 for l in linhas if l["resultado"] == r) for r in ("OK", "Alerta", "Falha")}
    partes = ["# Qualidade dos dados: evidências de validação\n", AVISO,
              "O notebook `04_qualidade_dados` roda estas verificações a cada execução do pipeline e grava o resultado em `passos_gold.qualidade_dados`. "
              "A página 5 do dashboard mostra a mesma tabela.\n",
              f"**Resultado desta execução:** {contagem['OK']} verificações OK, {contagem['Alerta']} alertas e {contagem['Falha']} falhas.\n",
              "* **OK**: a regra foi atendida.",
              "* **Alerta**: limitação conhecida da planilha de origem, tratada e documentada. Não impede o uso, mas pede cuidado na leitura.",
              "* **Falha**: invalida as análises e precisa ser corrigida antes de usar os dados. O pipeline para se houver alguma.\n"]
    for grupo in dict.fromkeys(l["grupo"] for l in linhas):
        partes += [f"\n## {grupo}\n", "| Id | Tabela | O que é verificado | Resultado | Observado | Esperado | Detalhe |", "|---|---|---|---|---|---|---|"]
        partes += [f"| {l['id_verificacao']} | `{l['tabela']}` | {celula(l['verificacao'])} | **{l['resultado']}** | {celula(l['valor_observado'])} | {celula(l['valor_esperado'])} | {celula(l['detalhe'])} |"
                   for l in linhas if l["grupo"] == grupo]
    gravar("docs/qualidade_dos_dados.md", "\n".join(partes))
    return contagem


# --------------------------------------------------------------------------------------- Genie
def genie():
    espaco = json.loads(ler("genie/espaco_genie.json"))
    referencia = json.loads(ler("genie/resultados_de_referencia.json"))
    instrucoes = espaco["instructions"]
    junta = lambda trechos: "".join(trechos)

    partes = ["# Agente Genie: contexto de negócio e semântica\n", AVISO,
              "Tudo o que está aqui é enviado ao agente pelo notebook `08_genie_agente`. O arquivo `genie/espaco_genie.json` é a configuração completa, no formato da API.\n",
              "## 1. Dados que o agente enxerga\n", "| Objeto | Para que serve |", "|---|---|"]
    partes += [f"| `{t['identifier']}` | {celula(junta(t.get('description', [])))} |" for t in espaco["data_sources"]["tables"]]
    partes += [f"| `{t['identifier']}` (metric view) | {celula(junta(t.get('description', [])))} |" for t in espaco["data_sources"].get("metric_views", [])]
    partes.append("\nO significado de cada coluna vem dos comentários do Unity Catalog ([dicionário de dados](../docs/dicionario_de_dados.md)). "
                  "Na configuração do agente entram os complementos abaixo: sinônimos usados por quem pergunta e colunas de categoria, para o Genie reconhecer valores como \"Topázio\" ou \"Alta\".\n")
    partes += ["| Tabela | Coluna | Sinônimos | Categoria? |", "|---|---|---|---|"]
    for tabela in espaco["data_sources"]["tables"]:
        for coluna in tabela.get("column_configs", []):
            if coluna.get("exclude"):
                partes.append(f"| `{tabela['identifier'].split('.')[-1]}` | `{coluna['column_name']}` | (coluna técnica, escondida do agente) | |")
            else:
                partes.append(f"| `{tabela['identifier'].split('.')[-1]}` | `{coluna['column_name']}` | {', '.join(coluna.get('synonyms', []))} | {'sim' if coluna.get('enable_entity_matching') else ''} |")

    partes += ["\n## 2. Relacionamento entre as tabelas\n", "| De | Para | Condição | Tipo | Uso |", "|---|---|---|---|---|"]
    for juncao in instrucoes["join_specs"]:
        tipo = re.search(r"TYPE_(\w+)--", juncao["sql"][1]).group(1).replace("_", " ").lower()
        partes.append(f"| `{juncao['left']['alias']}` | `{juncao['right']['alias']}` | `{celula(juncao['sql'][0])}` | {tipo} | {celula(junta(juncao.get('comment', [])))} |")

    partes += ["\n## 3. Instruções gerais (contexto de negócio, níveis de agregação, regras de cálculo e limites de interpretação)\n",
               "Texto enviado ao agente, sem alterações:\n", "```text", junta(instrucoes["text_instructions"][0]["content"]).strip(), "```"]

    partes += ["\n## 4. Métricas, filtros e dimensões em SQL\n",
               "As mesmas fórmulas da metric view `passos_gold.metricas_pede`, escritas sobre `fato_aluno_ano`.\n",
               "| Tipo | Nome | SQL | Sinônimos | Observação |", "|---|---|---|---|---|"]
    for tipo, chave in (("Medida", "measures"), ("Filtro", "filters"), ("Dimensão", "expressions")):
        for trecho in instrucoes.get("sql_snippets", {}).get(chave, []):
            partes.append(f"| {tipo} | {trecho['display_name']} | `{celula(junta(trecho['sql']))}` | {', '.join(trecho.get('synonyms', []))} | {celula(junta(trecho.get('instruction', [])))} |")

    partes += ["\n## 5. Perguntas de negócio sugeridas\n", "Aparecem na tela inicial do agente.\n"]
    partes += [f"{i}. {junta(p['question'])}" for i, p in enumerate(sorted(espaco["config"]["sample_questions"], key=lambda p: junta(p["question"])), start=1)]

    partes += ["\n## 6. Consultas de exemplo\n", "Ensinam ao agente os padrões que mais geram erro.\n"]
    for exemplo in instrucoes["example_question_sqls"]:
        partes += [f"**{junta(exemplo['question'])}**\n", f"*Quando usar:* {junta(exemplo.get('usage_guidance', []))}\n", "```sql", junta(exemplo["sql"]).strip(), "```\n"]
    gravar("genie/contexto_semantico.md", "\n".join(partes))

    partes = ["# Perguntas de validação do Genie e SQL de referência\n", AVISO,
              "Estas perguntas são gravadas como *benchmarks* do agente (notebook 08) e executadas pela API no notebook 10. "
              "O resultado esperado abaixo vem do SQL de referência rodado sobre a camada Gold. A comparação com as respostas do Genie está em [docs/validacao_genie.md](../docs/validacao_genie.md).\n"]
    for codigo, item in referencia.items():
        partes += [f"## {codigo} · {item['pergunta']}\n", f"**O que testa:** {item['o_que_testa']}\n", "```sql", item["sql_de_referencia"].strip(), "```\n",
                   f"**Resultado esperado:** `{json.dumps(item['resultado_esperado'], ensure_ascii=False)}`\n"]
    gravar("genie/perguntas_de_validacao.md", "\n".join(partes))
    return len(referencia)


# --------------------------------------------------------------------------------------- respostas às 11 perguntas
def _numero_br(valor):
    """Formata números no padrão brasileiro, sem mexer em textos e identificadores."""
    if valor in ("", None):
        return ""
    if re.fullmatch(r"-?\d+\.\d+", valor):
        return valor.rstrip("0").rstrip(".").replace(".", ",") if "." in valor else valor
    if valor in ("True", "False"):
        return "sim" if valor == "True" else "não"
    return valor


# --------------------------------------------------------------------------------------- validação do Genie
def _tabela_md(colunas, linhas):
    partes = ["| " + " | ".join(colunas) + " |", "|" + "|".join("---" for _ in colunas) + "|"]
    partes += ["| " + " | ".join(celula(_numero_br(str(v))) for v in linha) + " |" for linha in linhas]
    return partes


def _sql_recolhido(titulo, sql):
    return ["<details>", f"<summary>{titulo}</summary>\n", "```sql", sql.strip(), "```\n", "</details>\n"]


def validacao_genie():
    registro = json.loads(ler("genie/validacao_rodadas.json"))
    referencia = json.loads(ler("genie/resultados_de_referencia.json"))
    rodadas, perguntas = registro["rodadas"], registro["perguntas"]
    assert list(perguntas) == list(referencia), "As perguntas do registro de validação precisam ser as mesmas do notebook 08."
    for rodada in rodadas:      # o resumo de cada rodada precisa bater com os vereditos por pergunta
        chave = f"rodada_{rodada['rodada']}"
        assert sum(1 for p in perguntas.values() if p[chave] == "Igual") == rodada["igual"], chave
        assert len(perguntas) == rodada["perguntas"]
    ultima = rodadas[-1]

    partes = ["# Validação do Genie contra SQL de referência\n", AVISO.replace("altere o notebook de origem", "altere `genie/validacao_rodadas.json`"),
              f"**Resultado.** O agente **{registro['agente']}** respondeu a {ultima['perguntas']} perguntas de validação. "
              f"Na 1ª rodada, {rodadas[0]['igual']} respostas ficaram iguais ao SQL de referência. As {rodadas[0]['diferente']} divergências foram analisadas e viraram ajustes. "
              f"Na {ultima['rodada']}ª rodada, {ultima['igual']} de {ultima['perguntas']} ficaram iguais.\n",
              "O enunciado pede a validação de pelo menos cinco perguntas. Foram usadas 15, para cobrir as 11 perguntas de negócio e os erros mais prováveis: "
              "régua de defasagem errada, comparação de médias em vez dos mesmos alunos, percentual com denominador errado e permanência calculada sobre o ano sem seguinte.\n",
              "## 1. Como a validação é feita\n",
              "1. As perguntas e o SQL de referência ficam no notebook `08_genie_agente` e são gravados no agente como *benchmarks* ([lista completa](../genie/perguntas_de_validacao.md)).",
              "2. O notebook `10_validacao_genie` faz cada pergunta ao agente pela API de conversas do Genie, em uma conversa nova, e guarda o SQL gerado, o resultado e a resposta em texto.",
              "3. O SQL de referência roda sobre a mesma camada Gold, e os dois resultados são comparados.",
              "4. Cada execução é gravada como uma nova rodada em `workspace.passos_gold.genie_validacao`, para o histórico de ajustes não se perder.\n",
              "**Critério de comparação.** Não depende do nome nem da ordem das colunas e das linhas. As colunas de categoria da referência (ano, fase, Pedra) viram a chave das linhas, "
              "e cada medida é conferida linha a linha, com tolerância de 0,06 para arredondamento. Colunas a mais no resultado do Genie são aceitas.\n",
              "| Veredito | Significado |", "|---|---|",
              "| Igual | Todas as colunas da referência aparecem no resultado do Genie, com os mesmos valores em cada linha |",
              "| Igual (escala ou arredondamento) | Os mesmos números em outra escala (0,538 em vez de 53,8) ou com menos casas |",
              "| Parcial | As medidas conferem mas as categorias vieram diferentes, ou só parte das medidas confere |",
              "| Diferente | As medidas não conferem, ou o número de linhas é outro |",
              "| Sem consulta / Erro | O Genie respondeu sem gerar SQL, ou a chamada falhou |\n",
              registro["reconferencia"] + "\n",
              "## 2. Resultado por rodada\n",
              "| Rodada | Quando (UTC) | Perguntas | Igual | Parcial | Diferente | Tempo médio por pergunta | Contexto |", "|---|---|---|---|---|---|---|---|"]
    partes += [f"| {r['rodada']}ª | {r['executado_em_utc']} | {r['perguntas']} | {r['igual']} | {r['parcial']} | {r['diferente']} | {r['segundos_por_pergunta']} s | {celula(r['contexto'])} |" for r in rodadas]

    partes += ["\n## 3. Resultado por pergunta\n", "| Código | Pergunta | O que testa | " + " | ".join(f"{r['rodada']}ª rodada" for r in rodadas) + " |",
               "|---|---|---|" + "---|" * len(rodadas)]
    for codigo, item in referencia.items():
        vereditos = " | ".join(("**" + perguntas[codigo][f"rodada_{r['rodada']}"] + "**") if perguntas[codigo][f"rodada_{r['rodada']}"] != "Igual" else "Igual" for r in rodadas)
        partes.append(f"| {codigo} | {celula(item['pergunta'])} | {celula(item['o_que_testa'])} | {vereditos} |")

    partes += ["\n## 4. Divergências da 1ª rodada: análise e ajuste\n",
               "A comparação automática só aponta onde olhar. Cada divergência foi lida no SQL que o Genie escreveu.\n"]
    for d in registro["divergencias"]:
        partes += [f"### {d['codigo']} · {referencia[d['codigo']]['pergunta']}\n", f"**Tipo:** {d['tipo']}\n",
                   "| | Resultado |", "|---|---|", f"| Referência na {d['rodada']}ª rodada | `{celula(d['resultado_referencia'])}` |", f"| Genie | `{celula(d['resultado_genie'])}` |\n",
                   f"**O que aconteceu.** {d['analise']}\n", f"**Ajuste.** {d['ajuste']}\n"]
        partes += _sql_recolhido(f"SQL que o Genie escreveu na {d['rodada']}ª rodada", d["sql_genie"])

    partes += ["## 5. Explorações além do painel\n",
               "O enunciado pede que o Genie permita ir além do dashboard: partir de um indicador, fazer perguntas de aprofundamento e chegar a uma hipótese ou recomendação. "
               "As duas explorações abaixo foram feitas pela API, cada uma em uma única conversa, e estão gravadas em `workspace.passos_gold.genie_exploracao`. "
               "As perguntas seguintes não repetem o contexto (\"desses alunos\", \"desses mesmos alunos\"): o agente precisa mantê-lo.\n"]
    for e in registro["exploracoes"]:
        partes += [f"### {e['nome']}\n", f"**Ponto de partida.** {e['origem_no_painel']}.\n"]
        for i, passo in enumerate(e["passos"], start=1):
            partes += [f"**Pergunta {i}.** {passo['pergunta']}\n"] + _tabela_md(passo["colunas"], passo["resultado"]) + ["", f"*Leitura:* {passo['leitura']}\n"]
            partes += _sql_recolhido("SQL que o Genie escreveu", passo["sql_genie"])
        partes += [f"**Hipótese.** {e['hipotese']}\n", f"**Recomendação.** {e['recomendacao']}\n"]

    partes += ["## 6. Limites observados\n"] + [f"* {limite}" for limite in registro["limites"]]

    partes += [f"\n## 7. SQL do Genie e SQL de referência na {ultima['rodada']}ª rodada\n",
               "Para conferência, o SQL que o agente escreveu para cada pergunta, ao lado do SQL de referência.\n"]
    for codigo, item in referencia.items():
        p = perguntas[codigo]
        partes += [f"**{codigo} · {item['pergunta']}** · {p['rodada_' + str(ultima['rodada'])]} · {_numero_br(str(p['segundos']))} s\n", f"{p['detalhe']}\n"]
        partes += _sql_recolhido("SQL do Genie", p["sql_genie"]) + _sql_recolhido("SQL de referência", item["sql_de_referencia"])

    partes += ["## 8. Como repetir\n",
               "* Rode o notebook `10_validacao_genie`. Ele cria uma nova rodada e mostra os vereditos e as divergências.",
               "* Consulte o histórico: `SELECT rodada, codigo, veredito, detalhe_comparacao, sql_genie FROM workspace.passos_gold.genie_validacao ORDER BY rodada, codigo`.",
               "* As mesmas perguntas estão na aba **Benchmarks** do agente, para rodar a avaliação pela interface do Genie.",
               f"\n{registro['fonte']}"]
    gravar("docs/validacao_genie.md", "\n".join(partes))
    return f"{ultima['igual']}/{ultima['perguntas']} na {ultima['rodada']}ª rodada"


def respostas(pasta_export):
    fonte = ler("notebooks/06_respostas_perguntas_negocio.sql")
    partes = ["# Respostas às 11 perguntas de negócio\n", AVISO,
              "Este documento reúne, para cada pergunta do enunciado, o resultado das consultas do notebook `06_respostas_perguntas_negocio` e a leitura de cada resultado. "
              "As tabelas vêm da execução local do pipeline (`tests/run_local.py`), que roda os mesmos arquivos de notebook; no Databricks os números são os mesmos. "
              "O SQL de cada consulta está no notebook.\n"]
    tabelas = 0
    for bloco in re.split(r"^-- COMMAND -+\s*$", fonte, flags=re.M)[1:]:
        bloco = bloco.strip()
        if bloco.startswith("-- MAGIC %md"):
            texto = "\n".join(l[len("-- MAGIC"):].lstrip(" ") if l.strip() != "-- MAGIC" else "" for l in bloco.splitlines()[1:])
            partes.append(texto.strip() + "\n")
        elif bloco.startswith("-- MAGIC %python"):
            titulo = re.search(r"# (\d+[a-z]-bis\. .+)", bloco)
            if titulo:
                partes.append(f"### {titulo.group(1)}\n\n*(Célula em Python: o resultado aparece no notebook, no Databricks.)*\n")
        else:
            identificacao = re.match(r"^-- (\d+[a-z])\. (.+)", bloco)
            if not identificacao:
                continue
            codigo, titulo = identificacao.groups()
            partes.append(f"### {codigo}. {titulo}\n")
            caminho = os.path.join(pasta_export, "respostas", f"{codigo}.csv")
            if os.path.exists(caminho):
                with open(caminho, encoding="utf-8") as arquivo:
                    linhas = list(csv.reader(arquivo))
                if linhas:
                    cabecalho, dados = linhas[0], linhas[1:]
                    partes += ["| " + " | ".join(cabecalho) + " |", "|" + "---|" * len(cabecalho)]
                    partes += ["| " + " | ".join(celula(_numero_br(str(v))) for v in linha) + " |" for linha in dados[:30]]
                    if len(dados) > 30:
                        partes.append(f"\n*(primeiras 30 de {len(dados)}{'+' if len(dados) >= 60 else ''} linhas)*")
                    partes.append("")
                    tabelas += 1
    gravar("docs/respostas_perguntas_de_negocio.md", "\n".join(partes))
    return tabelas


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--export", default=os.path.join(RAIZ, ".local", "export"))
    args = parser.parse_args()
    colunas, medidas = dicionario_de_dados()
    contagem = qualidade_dos_dados(args.export)
    perguntas = genie()
    tabelas = respostas(args.export)
    validacao = validacao_genie()
    print(f"{colunas} colunas e {medidas} medidas no dicionário · qualidade: {contagem} · {perguntas} perguntas de validação · {tabelas} tabelas de resposta · validação do Genie: {validacao}")
