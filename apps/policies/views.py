from datetime import date, timedelta

from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import viewsets
from rest_framework.decorators import action

from apps.common.errors import ApiError

from .models import Policy
from .serializers import PolicySerializer


def _parse_date(value, name):
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ApiError(400, "BAD_REQUEST", f"Parâmetro '{name}' inválido: usa AAAA-MM-DD.")


class PolicyViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Policy.objects.order_by("id")
    serializer_class = PolicySerializer

    @extend_schema(parameters=[
        OpenApiParameter("source", int), OpenApiParameter("product", str),
        OpenApiParameter("status", str, description="active | expired"),
        OpenApiParameter("holder", str, description="contém, sem distinguir maiúsculas"),
        OpenApiParameter("from", str, description="start_date >= AAAA-MM-DD"),
        OpenApiParameter("to", str, description="start_date <= AAAA-MM-DD"),
    ])
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    def get_queryset(self):
        qs = super().get_queryset()
        p = self.request.query_params
        today = date.today()
        if p.get("source"):
            if not p["source"].isdigit():
                raise ApiError(400, "BAD_REQUEST", "Parâmetro 'source' tem de ser um número.")
            qs = qs.filter(source_id=int(p["source"]))
        if p.get("product"):
            qs = qs.filter(product=p["product"])
        if p.get("status") == "active":
            qs = qs.filter(end_date__gte=today)
        elif p.get("status") == "expired":
            qs = qs.filter(end_date__lt=today)
        elif p.get("status"):
            raise ApiError(400, "BAD_REQUEST", "Parâmetro 'status' tem de ser active ou expired.")
        if p.get("holder"):
            qs = qs.filter(holder_name__icontains=p["holder"])
        if p.get("from"):
            qs = qs.filter(start_date__gte=_parse_date(p["from"], "from"))
        if p.get("to"):
            qs = qs.filter(start_date__lte=_parse_date(p["to"], "to"))
        return qs

    @extend_schema(parameters=[OpenApiParameter("days", int, description="por omissão 30")])
    @action(detail=False, methods=["get"])
    def expiring(self, request):
        raw = request.query_params.get("days", "30")
        if not raw.isdigit():
            raise ApiError(400, "BAD_REQUEST", "Parâmetro 'days' tem de ser um inteiro >= 0.")
        today = date.today()
        qs = Policy.objects.filter(end_date__gte=today,
                                   end_date__lte=today + timedelta(days=int(raw))).order_by("end_date")
        page = self.paginate_queryset(qs)
        return self.get_paginated_response(self.get_serializer(page, many=True).data)
