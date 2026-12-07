from django.db import models


class Policy(models.Model):
    class Product(models.TextChoices):
        AUTO = "auto"
        HEALTH = "health"
        HOME = "home"
        LIFE = "life"

    class Status(models.TextChoices):
        ACTIVE = "active"
        EXPIRED = "expired"

    batch = models.ForeignKey("ingestion.IngestionBatch", on_delete=models.CASCADE, related_name="policies")
    source = models.ForeignKey("sources.Source", on_delete=models.CASCADE, related_name="policies")
    policy_number = models.CharField(max_length=60)
    holder_name = models.CharField(max_length=200)
    product = models.CharField(max_length=10, choices=Product.choices)
    start_date = models.DateField()
    end_date = models.DateField()
    premium_amount = models.DecimalField(max_digits=16, decimal_places=2)  # AOA
    status = models.CharField(max_length=10, choices=Status.choices)
    external_key = models.CharField(max_length=200)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["source", "external_key"], name="uniq_policy_per_source"),
        ]
