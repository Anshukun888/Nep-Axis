from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("office/", include("office.urls")),
    path("", include("website.urls")),
]
