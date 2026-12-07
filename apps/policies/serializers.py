from datetime import date

from rest_framework import serializers

from .models import Policy


class PolicySerializer(serializers.ModelSerializer):
    # calculado na hora: o estado nunca fica desatualizado (uma apólice expira sem ninguém a tocar)
    status = serializers.SerializerMethodField()

    class Meta:
        model = Policy
        fields = ["id", "source", "batch", "policy_number", "holder_name", "product",
                  "start_date", "end_date", "premium_amount", "status"]

    def get_status(self, obj) -> str:
        return "active" if obj.end_date >= date.today() else "expired"
