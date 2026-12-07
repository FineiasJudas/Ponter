from rest_framework import viewsets
from rest_framework.decorators import action

from .models import IngestionBatch
from .serializers import BatchSerializer, RejectedRecordSerializer


class BatchViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = IngestionBatch.objects.order_by("-id")
    serializer_class = BatchSerializer

    @action(detail=True, methods=["get"], serializer_class=RejectedRecordSerializer)
    def rejected(self, request, pk=None):
        qs = self.get_object().rejected_records.order_by("line_number")
        page = self.paginate_queryset(qs)
        return self.get_paginated_response(RejectedRecordSerializer(page, many=True).data)
