from django.contrib import admin

from .models import Policy


@admin.register(Policy)
class PolicyAdmin(admin.ModelAdmin):
    list_display = ("policy_number", "holder_name", "product", "end_date", "source")
    list_filter = ("product", "source")
