from rest_framework import serializers

from .models import IngestionBatch, RejectedRecord


class BatchSerializer(serializers.ModelSerializer):
    class Meta:
        model = IngestionBatch
        fields = ["id", "source", "status", "total", "accepted", "rejected",
                  "error_message", "started_at", "finished_at"]


class RejectedRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = RejectedRecord
        fields = ["id", "line_number", "reason_code", "reason_detail", "raw"]
