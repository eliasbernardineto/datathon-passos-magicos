# Dado de origem

A planilha `BASE DE DADOS PEDE - DATATHON.xlsx` **não é versionada** neste repositório.

O notebook `01_bronze_ingestao` busca o arquivo no repositório oficial do curso e confere o conteúdo:

| | |
|---|---|
| Origem | https://github.com/FIAP/Pos_Tech_DTAT/tree/main/Fase%205/Datathon |
| Commit fixado | `c06a3860973633958a959156c77795c6d02cbf81` |
| SHA-256 esperado | `5012427bd235b7edf28746d771344c60481547c515b693e3771091b05b69fcd4` |
| Abas | PEDE2022 (860 linhas), PEDE2023 (1.014), PEDE2024 (1.156), PEDE2025 (1.062) |

No Databricks, o arquivo fica no volume `workspace.passos_bronze.landing`. Na execução local (`tests/run_local.py`), ele é baixado para esta pasta.

Se o download estiver bloqueado, baixe o arquivo pelo link acima e coloque-o no volume (Catalog > passos_bronze > landing > Upload to this volume) ou nesta pasta.
