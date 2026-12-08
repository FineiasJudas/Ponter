# Kit de testes da consola

Todos os ficheiros estão em `samples/`. Os nomes das fontes têm de ser **únicos**: usa os nomes sugeridos.
Para as datas do ficheiro de demonstração fazerem sentido, gera-o no próprio dia do teste:

    python3 samples/gerar_demo.py

## 1. Fontes (guardar mapeamento)

| Teste | Nome | Tipo | Mapeamento (colar no JSON) | Resultado esperado |
|---|---|---|---|---|
| Fonte CSV válida | `Corretor PT` | csv | botão "Exemplo: CSV em português" | fonte criada |
| Mapeamento inválido | `Teste inválido` | csv | `samples/mapping_invalido.json` | erro 422: "Campos canónicos sem mapeamento: holder_name, product, ..." |
| Coluna que não existe | `Coluna errada` | csv | `samples/mapping_coluna_errada.json` | fonte criada (o erro só aparece ao ingerir, ver 2c) |
| Fonte REST (payload) | `Parceiro REST` | rest | botão "Exemplo: REST JSON" | fonte criada |
| REST com URL ativo | `REST URL ok` | rest | `samples/mapping_rest_url_ok.json` | fonte criada |
| REST com URL em baixo | `REST URL 503` | rest | `samples/mapping_rest_url_503.json` | fonte criada |

## 2. Ingerir (enviar dados)

| # | Fonte | Dados | Resultado esperado |
|---|---|---|---|
| a | `Corretor PT` | `apolices_demo.csv` | **12 aceites, 4 rejeitados** (BAD_DATE, OUT_OF_RANGE, UNKNOWN_PRODUCT, DUPLICATE) |
| b | `Corretor PT` | o mesmo ficheiro outra vez | **0 aceites, 16 rejeitados**, tudo `DUPLICATE`, com aviso (idempotência) |
| c | `Coluna errada` | `apolices_limpo.csv` | **422**, lote falhou: "Coluna(s) em falta no ficheiro: numero_apolice." Nada gravado |
| d | `Corretor PT` | `csv_coluna_em_falta.csv` | **422**, lote falhou: "Coluna(s) em falta no ficheiro: premio." |
| e | `Corretor PT` | `apolices_grande.csv` (gerar com `--grande`) | **413**, nenhum lote criado |
| f | `Parceiro REST` | botão "Exemplo de JSON" | 2 aceites, 1 rejeitado (`UNKNOWN_PRODUCT`) |
| g | `Parceiro REST` | colar `samples/rest_payload_sujo.json` | **1 aceite, 5 rejeitados**: MISSING_FIELD, BAD_DATE, DATE_ORDER, BAD_TYPE, DUPLICATE |
| h | `REST URL ok` | caixa vazia (usa o URL) | 2 aceites, 1 rejeitado (precisa do servidor mock, abaixo) |
| i | `REST URL 503` | caixa vazia | **502**, lote falhou: "A fonte respondeu HTTP 503." |

### Servidor mock (para h e i)
Com o Docker a correr (precisa de `docker compose up --build` uma vez para a imagem incluir o ficheiro):

    docker compose exec web python samples/servidor_mock.py

Deixa este terminal aberto enquanto testas h e i. Para parar: Ctrl+C.

## 3. Lotes (auditoria)

Sem dados para enviar: abre o separador depois dos testes acima.
- Deves ver um lote por ingestão, com o estado em cor e texto: concluído (a, b, f, g, h) e **falhou** (c, d, i).
- Clica no lote de **a**: 4 rejeitados com a linha e o motivo (por exemplo `BAD_DATE` na linha 14).
- No lote de **c**, o motivo aparece por baixo do estado.
- O lote de **e** não existe (o 413 recusa antes de criar lote).

## 4. Apólices (consulta), depois de fazer 2a (12 apólices do `Corretor PT`)

| Filtro | Resultado esperado |
|---|---|
| sem filtros | 12 apólices (+ as da fonte REST, se já as ingeriste) |
| Fonte = Corretor PT | 12 |
| Ramo = auto | 5 |
| Estado = ativa / expirada | 9 / 3 (AP-5006, AP-5007 e **AP-5008, que expirou ontem**) |
| Ramo = auto + Estado = ativa | 4 |
| Segurado contém `ana` | 2 (Ana Silva tem 2 apólices) |
| A expirar em 30 dias | 3 (AP-5001 em 10 dias, AP-5002 em 25, AP-5009 em 30) |
| A expirar em 15 dias | 1 (AP-5001) |
| A expirar em 7 dias | 0 |

As datas são relativas ao dia em que geraste o ficheiro: se testares noutro dia, volta a gerá-lo
e usa um nome de fonte novo, ou apaga a base com `docker compose down -v`.
