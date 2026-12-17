from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.views.generic import TemplateView

from website.views import preview_reviews

urlpatterns = [
    path("admin/", admin.site.urls),
    path("office/", include("office.urls")),
    path("", include("website.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    # With DEBUG on, Django shows its own error pages. These addresses show ours.
    urlpatterns += [
        path("preview-reviews/", preview_reviews),
        path("preview-404/", TemplateView.as_view(template_name="404.html")),
        path("preview-500/", TemplateView.as_view(template_name="500.html")),
    ]
