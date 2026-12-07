from django.conf import settings
from drf_spectacular.utils import OpenApiTypes, extend_schema
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.common.errors import ApiError
from apps.ingestion.errors import FileTooLarge
from apps.ingestion.models import IngestionBatch
from apps.ingestion.services import ingest_csv

from .models import Source
from .serializers import SourceSerializer


class SourceViewSet(mixins.CreateModelMixin, mixins.ListModelMixin,
                    mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    queryset = Source.objects.order_by("id")
    serializer_class = SourceSerializer

    @extend_schema(request={"multipart/form-data": {"type": "object",
                            "properties": {"file": {"type": "string", "format": "binary"}}}},
                   responses=OpenApiTypes.OBJECT)
    @action(detail=True, methods=["post"])
    def ingest(self, request, pk=None):
        source = self.get_object()
        if source.type != Source.Type.CSV:
            raise ApiError(400, "UNSUPPORTED_SOURCE", f"Fontes do tipo '{source.type}' ainda não são suportadas.")
        upload = request.FILES.get("file")
        if upload is None:
            raise ApiError(400, "MISSING_FILE", "Envia o CSV no campo multipart 'file'.")

        try:
            batch = ingest_csv(source, upload.read(), settings.MAX_UPLOAD_BYTES)
        except FileTooLarge as e:
            raise ApiError(413, "FILE_TOO_LARGE", str(e))

        if batch.status == IngestionBatch.Status.FAILED:
            raise ApiError(422, "INVALID_MAPPING", batch.error_message, batch_id=batch.id)

        body = {"batch_id": batch.id, "status": batch.status,
                "total": batch.total, "accepted": batch.accepted, "rejected": batch.rejected}
        if batch.total > 0 and batch.accepted == 0:
            body["warning"] = "Todos os registos foram rejeitados. Vê /api/batches/{id}/rejected/."
        return Response(body, status=201)
