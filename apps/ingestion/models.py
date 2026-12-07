from django.db import models


class IngestionBatch(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending"
        PROCESSING = "processing"
        COMPLETED = "completed"
        FAILED = "failed"

    source = models.ForeignKey("sources.Source", on_delete=models.CASCADE, related_name="batches")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    total = models.PositiveIntegerField(default=0)
    accepted = models.PositiveIntegerField(default=0)
    rejected = models.PositiveIntegerField(default=0)
    error_message = models.CharField(max_length=500, blank=True)  # lote failed: porquê
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)


class RejectedRecord(models.Model):
    batch = models.ForeignKey(IngestionBatch, on_delete=models.CASCADE, related_name="rejected_records")
    raw = models.JSONField()
    reason_code = models.CharField(max_length=20)
    reason_detail = models.CharField(max_length=300)
    line_number = models.PositiveIntegerField()
