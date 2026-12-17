from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("book/", views.book, name="book"),
    path("availability/", views.availability, name="availability"),
    path("booking/<uuid:token>/", views.booking_done, name="booking_done"),
]
