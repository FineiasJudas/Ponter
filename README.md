# Ponter

Ponte de integração de dados de apólices de seguros: recebe de várias fontes, valida, normaliza e entrega tudo limpo por uma API. O que falha nunca se perde: fica guardado com o motivo.

> **Nota:** demonstração com dados fictícios, a partir do que estudei sobre como funcionam os seguros em geral.

**Stack:** Python, Django 5, Django REST Framework, PostgreSQL, Docker, GitHub Actions, drf-spectacular (Swagger).

## Como correr (3 comandos)

    git clone git@github.com:FineiasJudas/Ponter.git
    cd Ponter
    docker compose up --build

Depois abre:
- Consola de testes: http://localhost:8000/
- Swagger (API): http://localhost:8000/api/docs/

Para experimentar: na consola, cria uma fonte com "Exemplo: CSV em português" e carrega
`samples/apolices_limpo.csv` e depois `samples/apolices_com_erros.csv` (e outra vez, para ver a idempotência).

## O que faz

1. Carrega um CSV para uma **fonte** com um mapeamento em JSON (colunas, ramos, formato de data, moeda).
2. Mapeia, converte (ex.: USD para AOA) e valida cada registo.
3. Guarda as apólices válidas num esquema canónico e as rejeitadas com o código e o motivo.
4. Entrega as apólices limpas por REST, com filtros e paginação.

Códigos de rejeição: `MISSING_FIELD`, `BAD_TYPE`, `BAD_DATE`, `DATE_ORDER`, `OUT_OF_RANGE`, `UNKNOWN_PRODUCT`, `DUPLICATE`.

## Estado dos requisitos

- [x] RF1 Fontes · RF2 Ingestão de CSV · RF4 Mapeamento · RF5 Validação · RF6 Rejeitados com motivo
- [x] RF7 Consulta com filtros e paginação · RF8 Resumo do lote
- [x] RF10 Idempotência · RF11 Apólices a expirar em N dias
- [ ] RF3 Ingestão de API REST JSON (próximo passo)
- [ ] RF9 SOAP, RF12 Sinistros, RF13 Exposição SOAP

## Desenvolvimento e testes (sem Docker)

    python3 -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt
    export USE_SQLITE=1
    python manage.py migrate
    python manage.py runserver
    pytest -q

## Limitações conhecidas

- Demonstração: a API não tem autenticação (dados fictícios, uso local).
- Só fontes CSV estão ativas; REST e SOAP de origem ficam como trabalho futuro.
- A taxa de câmbio vem do mapeamento (fixa), não de um serviço externo.
- O estado ativa/expirada é calculado na consulta, a partir da data de fim.
