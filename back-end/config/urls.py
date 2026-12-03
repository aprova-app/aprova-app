from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include("api.urls")),
    path("api/enem/", include("apps.enem.urls")),
    path("api/usuarios/", include("apps.usuarios.urls")),
]
