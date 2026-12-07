from django.contrib import admin
from django.urls import include, path
from django.views.generic import TemplateView
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.routers import DefaultRouter

from apps.common.views import health
from apps.ingestion.views import BatchViewSet
from apps.policies.views import PolicyViewSet
from apps.sources.views import SourceViewSet

router = DefaultRouter()
router.register("sources", SourceViewSet, basename="source")
router.register("batches", BatchViewSet, basename="batch")
router.register("policies", PolicyViewSet, basename="policy")

urlpatterns = [
    path("", TemplateView.as_view(template_name="console.html")),
    path("admin/", admin.site.urls),
    path("api/health/", health),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema")),
    path("api/", include(router.urls)),
]
