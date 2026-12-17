from django.contrib.admin.forms import AdminAuthenticationForm
from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="office_home"),
    path("week/", views.week, name="office_week"),
    path("bookings/", views.bookings, name="office_bookings"),
    path("new/", views.add, name="office_add"),
    path("charts/", views.charts, name="office_charts"),
    path("booking/<int:pk>/", views.booking, name="office_booking"),
    path("booking/<int:pk>/<str:status>/", views.status, name="office_status"),
    path(
        "login/",
        LoginView.as_view(template_name="office/login.html", authentication_form=AdminAuthenticationForm),
        name="office_login",
    ),
    path("logout/", LogoutView.as_view(), name="office_logout"),
]
