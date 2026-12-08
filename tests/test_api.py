"""Testes da API (pytest-django). Correr com: USE_SQLITE=1 pytest -q"""
import json
from datetime import date, timedelta
from pathlib import Path

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from apps.sources.models import Source

S = Path(__file__).resolve().parent.parent / "samples"
pytestmark = pytest.mark.django_db


@pytest.fixture
def client():
    return APIClient()


@pytest.fixture
def source():
    return Source.objects.create(name="Corretor A", type="csv",
                                 mapping=json.loads((S / "mapping_pt.json").read_text()))


def upload(client, source, content, name="x.csv"):
    f = SimpleUploadedFile(name, content, content_type="text/csv")
    return client.post(f"/api/sources/{source.id}/ingest/", {"file": f}, format="multipart")


def csv_with(rows):
    head = "apolice,segurado,ramo,inicio,fim,premio\n"
    return (head + "\n".join(",".join(map(str, r)) for r in rows)).encode()


def br(d):
    return d.strftime("%d/%m/%Y")


def test_caminho_feliz(client, source):
    r = upload(client, source, (S / "apolices_limpo.csv").read_bytes())
    assert r.status_code == 201
    assert (r.data["total"], r.data["accepted"], r.data["rejected"]) == (10, 10, 0)


def test_dados_sujos_contagens_e_motivos(client, source):
    r = upload(client, source, (S / "apolices_com_erros.csv").read_bytes())
    assert (r.data["total"], r.data["accepted"], r.data["rejected"]) == (8, 1, 7)
    rej = client.get(f"/api/batches/{r.data['batch_id']}/rejected/").json()
    assert {x["reason_code"] for x in rej["results"]} >= {"BAD_DATE", "DATE_ORDER", "DUPLICATE"}


def test_idempotencia(client, source):
    data = (S / "apolices_limpo.csv").read_bytes()
    upload(client, source, data)
    r = upload(client, source, data)
    assert (r.data["accepted"], r.data["rejected"]) == (0, 10)
    assert "warning" in r.data


def test_coluna_inexistente_lote_failed(client, source):
    r = upload(client, source, b"a,b\n1,2\n")
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "INVALID_MAPPING"
    assert "apolice" in r.json()["error"]["message"]
    assert client.get(f"/api/batches/{r.json()['error']['batch_id']}/").json()["status"] == "failed"


def test_criar_fonte_com_mapeamento_invalido(client):
    r = client.post("/api/sources/", {"name": "Má", "type": "csv", "mapping": {"fields": {}}}, format="json")
    assert r.status_code == 422
    assert "error" in r.json()


def test_ficheiro_grande_413(client, source, settings):
    settings.MAX_UPLOAD_BYTES = 10
    r = upload(client, source, b"x" * 50)
    assert r.status_code == 413


def test_filtros_e_a_expirar(client, source):
    today = date.today()
    rows = [
        ("AP-1", "Ana Silva", "AUTO", br(today - timedelta(days=300)), br(today + timedelta(days=10)), 1000),
        ("AP-2", "Bruno Costa", "VIDA", br(today - timedelta(days=300)), br(today + timedelta(days=200)), 1000),
        ("AP-3", "Carla Mendes", "AUTO", br(today - timedelta(days=500)), br(today - timedelta(days=5)), 1000),
    ]
    upload(client, source, csv_with(rows))
    j = client.get("/api/policies/?product=auto&status=active").json()
    assert [p["policy_number"] for p in j["results"]] == ["AP-1"]
    assert client.get("/api/policies/?status=expired").json()["count"] == 1
    assert client.get("/api/policies/?holder=bruno").json()["count"] == 1
    exp = client.get("/api/policies/expiring/?days=30").json()
    assert [p["policy_number"] for p in exp["results"]] == ["AP-1"]
    assert client.get("/api/policies/?from=lixo").status_code == 400


def test_health_e_docs(client):
    assert client.get("/api/health/").json() == {"status": "ok"}
    assert client.get("/api/schema/").status_code == 200


def test_consola_serve_html(client):
    r = client.get("/")
    assert r.status_code == 200
    assert b"Consola de testes" in r.content


# ---------- RF3: fonte REST JSON ----------
@pytest.fixture
def rest_source():
    return Source.objects.create(name="Parceiro REST", type="rest",
                                 mapping=json.loads((S / "mapping_rest.json").read_text()))


def post_json(client, source, payload):
    return client.post(f"/api/sources/{source.id}/ingest/", payload, format="json")


def test_rest_payload(client, rest_source):
    payload = json.loads((S / "rest_payload.json").read_text(encoding="utf-8"))
    r = post_json(client, rest_source, payload)
    assert r.status_code == 201
    assert (r.data["total"], r.data["accepted"], r.data["rejected"]) == (3, 2, 1)
    r2 = post_json(client, rest_source, {"records": payload})
    assert (r2.data["accepted"], r2.data["rejected"]) == (0, 3)  # idempotência


def test_rest_url_configurado(client, rest_source, monkeypatch):
    rest_source.mapping["rest"] = {"url": "http://fonte.exemplo/apolices"}
    rest_source.save()
    payload = json.loads((S / "rest_payload.json").read_text(encoding="utf-8"))
    monkeypatch.setattr("apps.ingestion.services.fetch_json", lambda url, max_bytes: payload)
    r = client.post(f"/api/sources/{rest_source.id}/ingest/", {}, format="json")
    assert r.status_code == 201 and r.data["accepted"] == 2


def test_rest_fonte_em_baixo_502(client, rest_source, monkeypatch):
    from apps.ingestion.errors import SourceUnavailable

    def boom(url, max_bytes):
        raise SourceUnavailable("A fonte respondeu HTTP 503.")

    rest_source.mapping["rest"] = {"url": "http://fonte.exemplo/apolices"}
    rest_source.save()
    monkeypatch.setattr("apps.ingestion.services.fetch_json", boom)
    r = client.post(f"/api/sources/{rest_source.id}/ingest/", {}, format="json")
    assert r.status_code == 502
    err = r.json()["error"]
    assert err["code"] == "SOURCE_UNAVAILABLE" and "503" in err["message"]
    assert client.get(f"/api/batches/{err['batch_id']}/").json()["status"] == "failed"


def test_rest_sem_url_e_sem_corpo_400(client, rest_source):
    r = client.post(f"/api/sources/{rest_source.id}/ingest/", {}, format="json")
    assert r.status_code == 400 and r.json()["error"]["code"] == "MISSING_PAYLOAD"


def test_rest_campo_em_falta_422(client, rest_source):
    r = post_json(client, rest_source, [{"numero": "X"}])
    assert r.status_code == 422 and "titular.nome" in r.json()["error"]["message"]


def test_criar_fonte_rest_com_url_invalido(client):
    m = json.loads((S / "mapping_rest.json").read_text())
    m["rest"] = {"url": "ftp://x"}
    r = client.post("/api/sources/", {"name": "R", "type": "rest", "mapping": m}, format="json")
    assert r.status_code == 422
