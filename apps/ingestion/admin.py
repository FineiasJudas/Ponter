from django.contrib import admin

from .models import IngestionBatch, RejectedRecord


@admin.register(IngestionBatch)
class BatchAdmin(admin.ModelAdmin):
    list_display = ("id", "source", "status", "total", "accepted", "rejected")

@admin.register(RejectedRecord)
class RejectedAdmin(admin.ModelAdmin):
    list_display = ("batch", "line_number", "reason_code", "reason_detail")
