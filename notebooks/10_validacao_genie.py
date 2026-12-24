# Databricks notebook source
# MAGIC %md
# MAGIC # 10 · Validação do Genie contra SQL de referência
# MAGIC
# MAGIC **O que este notebook faz**
# MAGIC
# MAGIC 1. Faz ao agente Genie, pela API de conversas, cada pergunta de validação definida no notebook 08.
# MAGIC 2. Guarda o SQL que o Genie escreveu, o resultado e a resposta em texto.
# MAGIC 3. Roda o SQL de referência e compara os dois resultados.
# MAGIC 4. Grava tudo em `passos_gold.genie_validacao`, uma linha por pergunta e rodada, para que as divergências fiquem registradas.
# MAGIC 5. Faz duas explorações com perguntas encadeadas (indicador do painel → perguntas de aprofundamento) e grava em `passos_gold.genie_exploracao`.
# MAGIC
# MAGIC **Como a comparação é feita**
# MAGIC
# MAGIC * A comparação não depende do nome nem da ordem das colunas e das linhas. Colunas a mais no resultado do Genie são aceitas.
# MAGIC * As colunas de categoria da referência (ano, fase, Pedra...) viram a chave das linhas, e cada medida é conferida **linha a linha**: o valor certo na categoria errada não passa.
# MAGIC * Números são iguais quando diferem em até 0,06 (arredondamento). Textos são comparados sem diferenciar maiúsculas.
# MAGIC * **Igual**: todas as colunas da referência aparecem no resultado do Genie, com os mesmos valores em cada linha. **Igual (escala ou arredondamento)**: os mesmos números em outra escala (0,538 em vez de 53,8) ou com menos casas. **Parcial**: as medidas conferem mas as categorias vieram diferentes, ou só parte das medidas confere. **Diferente**: as medidas não conferem. **Sem consulta**: o Genie respondeu sem gerar SQL.
# MAGIC * A comparação automática aponta onde olhar. A análise de cada divergência (o que o Genie entendeu, se o erro é dele ou da pergunta, e o ajuste feito) está em `docs/validacao_genie.md`.
# MAGIC
# MAGIC Cada execução vira uma nova **rodada**, então o histórico de ajustes fica preservado.

# COMMAND ----------

# MAGIC %run ./08_genie_agente

# COMMAND ----------

import json
import time
from datetime import datetime, timezone

ESPACO_ID = id_agente          # definido pelo notebook 08, que acabou de rodar
RAIZ_API = f"/api/2.0/genie/spaces/{ESPACO_ID}"
ESTADOS_FINAIS = {"COMPLETED", "FAILED", "CANCELLED", "QUERY_RESULT_EXPIRED"}


def perguntar(pergunta, conversa=None, espera_maxima=240):
    """Envia uma pergunta ao Genie (nova conversa ou continuação) e devolve SQL, texto e resultado."""
    inicio = time.time()
    saida = {"pergunta": pergunta, "status": None, "sql": None, "texto": None, "colunas": None, "linhas": None, "erro": None, "conversa": conversa}
    try:
        if conversa:
            envio = w.api_client.do("POST", f"{RAIZ_API}/conversations/{conversa}/messages", body={"content": pergunta})
            mensagem_id = envio.get("message_id") or envio.get("id")
        else:
            envio = w.api_client.do("POST", f"{RAIZ_API}/start-conversation", body={"content": pergunta})
            conversa, mensagem_id = envio["conversation_id"], envio["message_id"]
            saida["conversa"] = conversa
        mensagem = {}
        while time.time() - inicio < espera_maxima:
            time.sleep(3)
            mensagem = w.api_client.do("GET", f"{RAIZ_API}/conversations/{conversa}/messages/{mensagem_id}")
            if mensagem.get("status") in ESTADOS_FINAIS:
                break
        saida["status"] = mensagem.get("status")
        if mensagem.get("error"):
            saida["erro"] = json.dumps(mensagem["error"], ensure_ascii=False)[:800]
        textos = []
        for anexo in mensagem.get("attachments") or []:
            if anexo.get("text", {}).get("content"):
                textos.append(anexo["text"]["content"])
            if anexo.get("query") and saida["sql"] is None:
                saida["sql"] = anexo["query"].get("query")
                if anexo["query"].get("description"):
                    textos.insert(0, anexo["query"]["description"])
                identificador = anexo.get("attachment_id") or anexo.get("id")
                resultado = w.api_client.do("GET", f"{RAIZ_API}/conversations/{conversa}/messages/{mensagem_id}/attachments/{identificador}/query-result")
                resposta = resultado.get("statement_response", {})
                saida["colunas"] = [c["name"] for c in resposta.get("manifest", {}).get("schema", {}).get("columns", [])]
                saida["linhas"] = resposta.get("result", {}).get("data_array") or []
        saida["texto"] = "\n".join(textos) or None
    except Exception as erro:  # noqa: BLE001
        saida["status"], saida["erro"] = "ERRO_DE_API", str(erro)[:800]
    saida["segundos"] = round(time.time() - inicio, 1)
    return saida

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1. Comparação de resultados

# COMMAND ----------

def _numero(valor):
    if valor is None or isinstance(valor, bool):
        return None
    try:
        return float(valor)
    except (TypeError, ValueError):
        return None


def _tipo_e_valores(linhas, i):
    """Devolve ('num', [valores]) ou ('txt', [valores]) para a coluna i, na ordem das linhas."""
    valores = [l[i] if i < len(l) else None for l in linhas]
    numeros = [_numero(v) for v in valores]
    if any(n is not None for n in numeros) and all(n is not None or v is None for n, v in zip(numeros, valores)):
        return "num", numeros
    return "txt", ["" if v is None else str(v).strip().lower() for v in valores]


def _confere(tipo, a, b):
    """Compara duas listas de valores, posição a posição: 'igual', 'aproximada' (outra escala ou arredondamento) ou None."""
    if tipo == "txt":
        return "igual" if a == b else None
    if any((x is None) != (y is None) for x, y in zip(a, b)):
        return None
    pares = [(x, y) for x, y in zip(a, b) if x is not None]
    if all(abs(x - y) <= 0.06 for x, y in pares):
        return "igual"
    if (all(abs(x - y) <= 0.5 for x, y in pares) or all(abs(x - 100 * y) <= 0.06 for x, y in pares)
            or all(abs(100 * x - y) <= 0.06 for x, y in pares)):
        return "aproximada"
    return None


def _ordenada(tipo, valores):
    return sorted(valores, key=lambda v: (v is None, v if v is not None else 0)) if tipo == "num" else sorted(valores)


def comparar(referencia, genie, n_medidas=1):
    """Devolve (veredito, detalhe).

    Por convenção, as `n_medidas` últimas colunas da referência são as medidas; as demais são categorias.
    1) Cada coluna de categoria da referência precisa existir, com os mesmos valores, no resultado do Genie (em qualquer posição).
    2) As categorias viram a chave das linhas, e cada medida é conferida LINHA A LINHA: o valor certo na categoria errada não passa.
    3) Colunas a mais no resultado do Genie são aceitas e contadas no detalhe.
    """
    if genie is None:
        return "Sem consulta", "O Genie respondeu sem gerar uma consulta."
    if not genie:
        return "Diferente", "A consulta do Genie não devolveu linhas."
    if len(referencia) != len(genie):
        return "Diferente", f"A referência tem {len(referencia)} linha(s) e o Genie devolveu {len(genie)}."
    largura_ref, largura_genie = max(len(l) for l in referencia), max(len(l) for l in genie)
    col_ref = [_tipo_e_valores(referencia, i) for i in range(largura_ref)]
    col_genie = [_tipo_e_valores(genie, j) for j in range(largura_genie)]
    n_categorias = largura_ref - n_medidas
    extras = largura_genie - largura_ref
    nota = f" O Genie trouxe {extras} coluna(s) a mais." if extras > 0 else ""

    # 1) categorias: mesma lista de valores, em qualquer ordem de linhas
    par_categoria = []
    for tipo, valores in col_ref[:n_categorias]:
        achou = next((j for j, (tipo_g, valores_g) in enumerate(col_genie)
                      if tipo_g == tipo and j not in par_categoria and _confere(tipo, _ordenada(tipo, valores), _ordenada(tipo, valores_g)) == "igual"), None)
        par_categoria.append(achou)
    categorias_ok = all(j is not None for j in par_categoria)

    # 2) alinhamento das linhas pela chave de categorias (quando a chave existe e não se repete)
    def chave(linhas_em_colunas, indices, k):
        return tuple(round(linhas_em_colunas[i][1][k], 4) if linhas_em_colunas[i][0] == "num" and linhas_em_colunas[i][1][k] is not None
                     else linhas_em_colunas[i][1][k] for i in indices)

    n = len(referencia)
    ordem_ref, ordem_genie, alinhado = list(range(n)), list(range(n)), False
    if categorias_ok and n_categorias > 0:
        chaves_ref = [chave(col_ref, range(n_categorias), k) for k in range(n)]
        chaves_genie = [chave(col_genie, par_categoria, k) for k in range(n)]
        if len(set(chaves_ref)) == n and set(chaves_ref) == set(chaves_genie):
            posicao = {c: k for k, c in enumerate(chaves_genie)}
            ordem_genie, alinhado = [posicao[c] for c in chaves_ref], True
    elif n_categorias == 0 and n == 1:
        alinhado = True

    # 3) medidas: linha a linha quando há alinhamento; senão, só a lista de valores (e o veredito máximo é "Parcial")
    situacao_medidas = []
    for tipo, valores in col_ref[n_categorias:]:
        melhor = None
        for j, (tipo_g, valores_g) in enumerate(col_genie):
            if tipo_g != tipo or j in par_categoria:
                continue
            if alinhado:
                resultado = _confere(tipo, [valores[k] for k in ordem_ref], [valores_g[k] for k in ordem_genie])
            else:
                resultado = _confere(tipo, _ordenada(tipo, valores), _ordenada(tipo, valores_g))
            if resultado == "igual":
                melhor = "igual"
                break
            melhor = melhor or resultado
        situacao_medidas.append(melhor)

    if categorias_ok and alinhado and all(x == "igual" for x in situacao_medidas):
        return "Igual", f"Todas as {largura_ref} coluna(s) da referência conferem, linha a linha.{nota}"
    if categorias_ok and alinhado and all(situacao_medidas):
        return "Igual (escala ou arredondamento)", f"Os números conferem linha a linha, mas em outra escala ou com outro arredondamento.{nota}"
    if all(situacao_medidas) and not categorias_ok:
        return "Parcial", f"As medidas conferem, mas {par_categoria.count(None)} coluna(s) de categoria vieram diferentes.{nota}"
    if all(situacao_medidas):
        return "Parcial", f"Os valores das medidas conferem, mas não foi possível alinhar as linhas pela categoria.{nota}"
    if any(situacao_medidas):
        return "Parcial", f"Só {len(situacao_medidas) - situacao_medidas.count(None)} de {len(situacao_medidas)} medida(s) conferem.{nota}"
    return "Diferente", f"As medidas não conferem com a referência.{nota}"


# Testes rápidos da função de comparação
assert comparar([[2022, 30.1], [2023, 45.6]], [["2023", "45.63"], ["2022", "30.08"]])[0] == "Igual"
assert comparar([[2022, 30.1]], [["2022", "0.301"]])[0] == "Igual (escala ou arredondamento)"
assert comparar([["Em fase", 444]], [["em fase", "444", "41.8"]])[0] == "Igual"
assert comparar([[2022, 30.1]], [["2022", "55.0"]])[0] == "Diferente"
assert comparar([["1. Alta", 48.2]], [["Alta", "48.2"]])[0] == "Parcial"
assert comparar([["Pública", 906, 7.2]], [["Pública", "7.2"]], n_medidas=2)[0] == "Parcial"
assert comparar([[107]], [["131"]])[0] == "Diferente"
assert comparar([[107]], None)[0] == "Sem consulta"
# valor certo na categoria errada não pode passar
assert comparar([["A", 1.0], ["B", 2.0]], [["A", "2.0"], ["B", "1.0"]])[0] == "Diferente"
assert comparar([["A", 1.0], ["B", 2.0]], [["B", "2.0", "x"], ["A", "1.0", "y"]])[0] == "Igual"
assert comparar([[2024, "Alta", 50.0], [2024, "Baixa", 15.5]], [["Baixa", "2024", "15.5"], ["Alta", "2024", "50.0"]])[0] == "Igual"
assert comparar([[2022, 15.1], [2023, 24.9]], [["2022", "100.0"], ["2023", "100.0"]])[0] == "Diferente"
assert comparar([[None, 8.58], ["Pública", 7.2]], [["Pública", "7.2"]])[0] == "Diferente"

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. Rodada de validação

# COMMAND ----------

spark.sql("""
CREATE TABLE IF NOT EXISTS passos_gold.genie_validacao (
  rodada INT, executado_em TIMESTAMP, codigo STRING, pergunta STRING, o_que_testa STRING,
  sql_referencia STRING, resultado_referencia STRING, status_genie STRING, sql_genie STRING, resposta_genie STRING,
  resultado_genie STRING, veredito STRING, detalhe_comparacao STRING, segundos DOUBLE)
COMMENT 'Validação do agente Genie contra SQL de referência. Grão: uma linha por pergunta de validação e rodada. Cada execução do notebook 10 é uma nova rodada.'
""")
RODADA = (spark.sql("SELECT coalesce(max(rodada), 0) FROM passos_gold.genie_validacao").first()[0] or 0) + 1
AGORA = datetime.now(timezone.utc)
print(f"Rodada {RODADA} · {len(VALIDACAO)} perguntas · agente {ESPACO_ID}")

MEDIDAS_NA_REFERENCIA = {}              # código -> quantas colunas finais do SQL de referência são medidas, quando não for 1

registros = []
for codigo, pergunta, o_que_testa, sql_referencia in VALIDACAO:
    referencia = [list(l) for l in spark.sql(sql_referencia).collect()]
    resposta = perguntar(pergunta)
    veredito, detalhe = comparar(referencia, resposta["linhas"] if resposta["sql"] else None, MEDIDAS_NA_REFERENCIA.get(codigo, 1))
    if resposta["status"] != "COMPLETED":
        veredito, detalhe = "Erro", f"Status {resposta['status']}. {resposta['erro'] or ''}"
    registros.append((RODADA, AGORA, codigo, pergunta, o_que_testa, sql_referencia, json.dumps(referencia, ensure_ascii=False, default=str),
                      resposta["status"], resposta["sql"], resposta["texto"], json.dumps(resposta["linhas"], ensure_ascii=False)[:20000],
                      veredito, detalhe, resposta["segundos"]))
    print(f"{codigo} · {veredito:<32} · {resposta['segundos']:>5}s · {pergunta}")
    time.sleep(6)          # respeita o limite de perguntas por minuto da API

esquema = ("rodada int, executado_em timestamp, codigo string, pergunta string, o_que_testa string, sql_referencia string, resultado_referencia string, "
           "status_genie string, sql_genie string, resposta_genie string, resultado_genie string, veredito string, detalhe_comparacao string, segundos double")
spark.createDataFrame(registros, esquema).write.mode("append").saveAsTable("passos_gold.genie_validacao")

# COMMAND ----------

display(spark.sql(f"""
SELECT veredito, count(*) AS perguntas, concat_ws(', ', sort_array(collect_list(codigo))) AS codigos
FROM passos_gold.genie_validacao WHERE rodada = {RODADA} GROUP BY veredito ORDER BY perguntas DESC
"""))

# COMMAND ----------

# MAGIC %md
# MAGIC ### Divergências desta rodada, para análise
# MAGIC SQL de referência e SQL do Genie lado a lado, para todas as perguntas que não deram "Igual".

# COMMAND ----------

display(spark.sql(f"""
SELECT codigo, pergunta, veredito, detalhe_comparacao, o_que_testa, sql_referencia, sql_genie, resultado_referencia, resultado_genie, resposta_genie
FROM passos_gold.genie_validacao
WHERE rodada = {RODADA} AND veredito <> 'Igual'
ORDER BY codigo
"""))

# COMMAND ----------

# MAGIC %md
# MAGIC ### Histórico das rodadas

# COMMAND ----------

display(spark.sql("""
SELECT rodada, date_format(max(executado_em), 'yyyy-MM-dd HH:mm') AS executado_em_utc, count(*) AS perguntas,
       count_if(veredito = 'Igual') AS iguais,
       count_if(veredito = 'Igual (escala ou arredondamento)') AS iguais_com_outra_escala,
       count_if(veredito = 'Parcial') AS parciais,
       count_if(veredito IN ('Diferente', 'Sem consulta', 'Erro')) AS divergentes,
       round(100.0 * count_if(veredito LIKE 'Igual%') / count(*), 1) AS pct_de_acerto
FROM passos_gold.genie_validacao GROUP BY rodada ORDER BY rodada
"""))

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. Exploração além do dashboard
# MAGIC
# MAGIC Cada exploração parte de um número do painel e segue com perguntas encadeadas na mesma conversa, como faria um gestor. O Genie mantém o contexto entre as perguntas. A hipótese e a recomendação que saem de cada exploração estão em `docs/validacao_genie.md`.

# COMMAND ----------

EXPLORACOES = [
    ("A. Da prioridade Alta à ação",
     "Página 3 do painel: quantidade de alunos em prioridade Alta no último ano",
     ["Em 2025, quantos alunos estão em prioridade Alta em cada fase, e que percentual dos alunos avaliados da fase isso representa?",
      "Entre esses alunos de prioridade Alta de 2025, quais sinais de atenção aparecem mais?",
      "Quantos desses alunos de prioridade Alta são novatos e quantos são veteranos?"]),
    ("B. Da queda do IDA à causa provável",
     "Página 1 do painel: o IDA médio caiu de 2024 para 2025",
     ["O IDA médio caiu de 2024 para 2025. Olhando só os alunos avaliados nos dois anos, qual foi a variação média do IDA em cada fase de origem?",
      "A variação do IDA foi diferente para quem avançou de fase e para quem continuou na mesma fase?",
      "E o engajamento (IEG) desses mesmos alunos, também caiu de 2024 para 2025?"]),
]

spark.sql("""
CREATE TABLE IF NOT EXISTS passos_gold.genie_exploracao (
  rodada INT, executado_em TIMESTAMP, exploracao STRING, origem_no_painel STRING, passo INT, pergunta STRING,
  status_genie STRING, sql_genie STRING, resposta_genie STRING, colunas_genie STRING, resultado_genie STRING, segundos DOUBLE)
COMMENT 'Explorações com perguntas encadeadas feitas ao agente Genie a partir de indicadores do dashboard. Grão: uma linha por pergunta e rodada.'
""")
passos = []
for nome, origem, perguntas in EXPLORACOES:
    conversa = None
    for passo, pergunta in enumerate(perguntas, start=1):
        resposta = perguntar(pergunta, conversa)
        conversa = resposta["conversa"]
        passos.append((RODADA, AGORA, nome, origem, passo, pergunta, resposta["status"], resposta["sql"], resposta["texto"],
                       json.dumps(resposta["colunas"], ensure_ascii=False), json.dumps(resposta["linhas"], ensure_ascii=False)[:20000], resposta["segundos"]))
        print(f"{nome} · passo {passo} · {resposta['status']} · {resposta['segundos']}s")
        time.sleep(6)
spark.createDataFrame(passos, "rodada int, executado_em timestamp, exploracao string, origem_no_painel string, passo int, pergunta string, status_genie string, "
                              "sql_genie string, resposta_genie string, colunas_genie string, resultado_genie string, segundos double") \
     .write.mode("append").saveAsTable("passos_gold.genie_exploracao")

display(spark.sql(f"SELECT exploracao, passo, pergunta, resposta_genie, sql_genie, resultado_genie FROM passos_gold.genie_exploracao WHERE rodada = {RODADA} ORDER BY exploracao, passo"))

# COMMAND ----------

# MAGIC %md
# MAGIC ## 4. Documentação das tabelas no Unity Catalog

# COMMAND ----------

COLUNAS = {
    "passos_gold.genie_validacao": {
        "rodada": "Número da execução da validação. Cada execução do notebook 10 é uma nova rodada.",
        "executado_em": "Momento da execução (UTC).",
        "codigo": "Código da pergunta de validação (V01, V02...).",
        "pergunta": "Pergunta feita ao Genie, em linguagem natural.",
        "o_que_testa": "Regra de negócio que a pergunta põe à prova.",
        "sql_referencia": "SQL de referência, escrito e conferido pelo time.",
        "resultado_referencia": "Resultado do SQL de referência, em JSON.",
        "status_genie": "Situação final da mensagem na API do Genie (COMPLETED, FAILED...).",
        "sql_genie": "SQL gerado pelo Genie para a pergunta.",
        "resposta_genie": "Resposta em texto do Genie.",
        "resultado_genie": "Resultado da consulta do Genie, em JSON.",
        "veredito": "Comparação automática: Igual, Igual (escala ou arredondamento), Parcial, Diferente, Sem consulta ou Erro.",
        "detalhe_comparacao": "Explicação do veredito.",
        "segundos": "Tempo de resposta do Genie, em segundos.",
    },
    "passos_gold.genie_exploracao": {
        "rodada": "Número da execução (o mesmo da validação).",
        "executado_em": "Momento da execução (UTC).",
        "exploracao": "Nome da exploração: uma sequência de perguntas encadeadas na mesma conversa.",
        "origem_no_painel": "Indicador do dashboard que motivou a exploração.",
        "passo": "Ordem da pergunta dentro da exploração.",
        "pergunta": "Pergunta feita ao Genie.",
        "status_genie": "Situação final da mensagem na API do Genie.",
        "sql_genie": "SQL gerado pelo Genie.",
        "resposta_genie": "Resposta em texto do Genie.",
        "colunas_genie": "Nomes das colunas do resultado, em JSON.",
        "resultado_genie": "Resultado da consulta do Genie, em JSON.",
        "segundos": "Tempo de resposta do Genie, em segundos.",
    },
}
texto_sql = lambda texto: texto.replace("\\", "\\\\").replace("'", "\\'")           # aspas simples dentro de um texto SQL
for tabela, colunas in COLUNAS.items():
    for coluna, descricao in colunas.items():
        spark.sql(f"ALTER TABLE {tabela} ALTER COLUMN {coluna} COMMENT '{texto_sql(descricao)}'")
print("Colunas das tabelas de validação documentadas no Unity Catalog.")
