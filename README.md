# Ponte

Ponte de integração de dados de apólices de seguros: recebe de várias fontes, valida, normaliza e entrega por API. O que falha nunca se perde: fica guardado com o motivo.

> **Nota honesta:** demonstração feita em 1 dia, com dados fictícios, a partir do que estudei sobre como funcionam os seguros em geral.

## Estado atual
- [x] Base: projeto Django, Docker, modelos (Source, IngestionBatch, Policy, RejectedRecord)
- [x] Núcleo: conector CSV, mapeamento, validação, pipeline, ficheiros de exemplo, testes do núcleo
- [x] Serviço de gravação em transação + endpoints REST (RF1, RF2, RF7, RF8, RF11) com filtros, paginação e Swagger
- [x] Consola web de testes (uma página, 4 separadores) em http://localhost:8000/
- [ ] Bónus: REST/SOAP de origem, a expirar (RF11), sinistros

## Correr
    docker compose up --build

## Testes do núcleo (sem base de dados)
    python3 -m unittest tests.test_core -v

## Correr localmente (SQLite, sem Docker)
    export USE_SQLITE=1
    python manage.py makemigrations sources ingestion policies
    python manage.py migrate
    python manage.py runserver
    # Swagger: http://localhost:8000/api/docs/

## Testes completos
    USE_SQLITE=1 pytest -q

## Limitações conhecidas
- Demonstração: a API não tem autenticação (dados fictícios, uso local).
- Só fontes CSV estão ativas; REST e SOAP de origem ficam como trabalho futuro.
- A taxa de câmbio vem do mapeamento (fixa), não de um serviço externo.
