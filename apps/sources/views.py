from django.conf import settings
from drf_spectacular.utils import OpenApiTypes, extend_schema
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.common.errors import ApiError
from apps.ingestion.errors import FileTooLarge
from apps.ingestion.models import IngestionBatch
from apps.ingestion.services import ingest_csv, ingest_json, ingest_rest_url

from .models import Source
from .serializers import SourceSerializer


class SourceViewSet(mixins.CreateModelMixin, mixins.ListModelMixin,
                    mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    queryset = Source.objects.order_by("id")
    serializer_class = SourceSerializer

    @extend_schema(
        description=("CSV: multipart com o campo 'file'. REST: corpo JSON (lista de objetos ou "
                     "{\"records\": [...]}); com corpo vazio usa o URL configurado em mapping.rest.url."),
        request={"multipart/form-data": {"type": "object",
                                         "properties": {"file": {"type": "string", "format": "binary"}}},
                 "application/json": {"type": "array", "items": {"type": "object"}}},
        responses=OpenApiTypes.OBJECT)
    @action(detail=True, methods=["post"])
    def ingest(self, request, pk=None):
        source = self.get_object()
        max_bytes = settings.MAX_UPLOAD_BYTES

        if source.type == Source.Type.CSV:
            upload = request.FILES.get("file")
            if upload is None:
                raise ApiError(400, "MISSING_FILE", "Envia o CSV no campo multipart 'file'.")
            run = lambda: ingest_csv(source, upload.read(), max_bytes)  # noqa: E731
        elif source.type == Source.Type.REST:
            if int(request.META.get("CONTENT_LENGTH") or 0) > max_bytes:
                raise ApiError(413, "FILE_TOO_LARGE", f"Pedido acima de {max_bytes // (1024 * 1024)} MB.")
            payload = request.data
            if isinstance(payload, list) or (isinstance(payload, dict) and payload):
                run = lambda: ingest_json(source, payload)  # noqa: E731
            elif (source.mapping.get("rest") or {}).get("url"):
                run = lambda: ingest_rest_url(source, max_bytes)  # noqa: E731
            else:
                raise ApiError(400, "MISSING_PAYLOAD",
                               "Esta fonte REST não tem URL configurado: envia o JSON no corpo do pedido.")
        else:
            raise ApiError(400, "UNSUPPORTED_SOURCE", f"Fontes do tipo '{source.type}' ainda não são suportadas.")

        try:
            batch = run()
        except FileTooLarge as e:
            raise ApiError(413, "FILE_TOO_LARGE", str(e))

        if batch.status == IngestionBatch.Status.FAILED:
            code = getattr(batch, "failure_code", "INVALID_MAPPING")
            status = 502 if code == "SOURCE_UNAVAILABLE" else 422
            raise ApiError(status, code, batch.error_message, batch_id=batch.id)

        body = {"batch_id": batch.id, "status": batch.status,
                "total": batch.total, "accepted": batch.accepted, "rejected": batch.rejected}
        if batch.total > 0 and batch.accepted == 0:
            body["warning"] = "Todos os registos foram rejeitados. Vê /api/batches/{id}/rejected/."
        return Response(body, status=201)
