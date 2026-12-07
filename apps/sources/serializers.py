from rest_framework import serializers

from apps.common.errors import ApiError
from apps.ingestion.errors import MappingError
from apps.ingestion.mapping import validate_mapping

from .models import Source


class SourceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Source
        fields = ["id", "name", "type", "mapping", "created_at"]
        read_only_fields = ["id", "created_at"]

    def validate_mapping(self, value):
        try:
            validate_mapping(value)
        except MappingError as e:
            raise ApiError(422, "INVALID_MAPPING", str(e))
        return value
