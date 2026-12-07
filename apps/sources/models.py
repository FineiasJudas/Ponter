from django.db import models


class Source(models.Model):
    class Type(models.TextChoices):
        CSV = "csv"
        REST = "rest"
        SOAP = "soap"

    name = models.CharField(max_length=120, unique=True)
    type = models.CharField(max_length=4, choices=Type.choices)
    mapping = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.type})"
