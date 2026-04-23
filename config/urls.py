from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/schema/", SpectacularAPIView.as_view(), name="api-schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="api-schema"), name="api-docs"),
    path("api/v1/auth/", include("accounts.urls")),
    path("api/v1/tracking/", include("tracking.urls")),
    path("api/v1/emergencies/", include("emergencies.urls")),
    path("api/v1/hospitals/", include("hospitals.urls")),
    path("api/v1/ambulances/", include("ambulances.urls")),
    path("api/v1/ai/", include("ai.urls")),
]
