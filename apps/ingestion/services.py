"""Grava um lote: tudo numa transação, para uma falha a meio não deixar dados meio escritos."""
from django.db import transaction
from django.utils import timezone

from apps.policies.models import Policy

from .connectors import fetch_json, read_csv, read_json
from .errors import FileTooLarge, MappingError, SourceUnavailable
from .mapping import validate_mapping
from .models import IngestionBatch, RejectedRecord
from .pipeline import run_pipeline


def _close(batch, status, **fields):
    batch.status = status
    batch.finished_at = timezone.now()
    for k, v in fields.items():
        setattr(batch, k, v)
    batch.save()
    return batch


def _run(source, load_rows) -> IngestionBatch:
    """load_rows() devolve (posição, registo_cru). Erros estruturais -> lote failed, nada gravado."""
    batch = IngestionBatch.objects.create(source=source, status=IngestionBatch.Status.PROCESSING)
    try:
        validate_mapping(source.mapping)
        rows = load_rows()
        existing = set(Policy.objects.filter(source=source).values_list("external_key", flat=True))
        result = run_pipeline(rows, source.mapping, existing_keys=existing)

        with transaction.atomic():
            Policy.objects.bulk_create(
                [Policy(batch=batch, source=source, **rec) for _, rec in result.accepted],
                batch_size=1000,
            )
            RejectedRecord.objects.bulk_create(
                [RejectedRecord(batch=batch,
                                raw={str(k): v for k, v in r["raw"].items()},
                                reason_code=r["reason_code"],
                                reason_detail=r["reason_detail"][:300],
                                line_number=r["line_number"])
                 for r in result.rejected],
                batch_size=1000,
            )
            return _close(batch, IngestionBatch.Status.COMPLETED, total=result.total,
                          accepted=len(result.accepted), rejected=len(result.rejected))
    except MappingError as e:
        batch.failure_code = "INVALID_MAPPING"
        return _close(batch, IngestionBatch.Status.FAILED, error_message=str(e)[:500])
    except SourceUnavailable as e:
        batch.failure_code = "SOURCE_UNAVAILABLE"
        return _close(batch, IngestionBatch.Status.FAILED, error_message=str(e)[:500])


def ingest_csv(source, data: bytes, max_bytes: int) -> IngestionBatch:
    # ficheiro grande: recusado antes de criar lote (a view devolve 413)
    if len(data) > max_bytes:
        raise FileTooLarge(f"Ficheiro acima de {max_bytes // (1024 * 1024)} MB.")
    return _run(source, lambda: read_csv(data, source.mapping, max_bytes))


def ingest_json(source, payload) -> IngestionBatch:
    """RF3, modo 'payload enviado'."""
    return _run(source, lambda: read_json(payload, source.mapping))


def ingest_rest_url(source, max_bytes: int) -> IngestionBatch:
    """RF3, modo 'URL configurada' em mapping['rest']['url']."""
    url = (source.mapping.get("rest") or {}).get("url")
    return _run(source, lambda: read_json(fetch_json(url, max_bytes), source.mapping))
