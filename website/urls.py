from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("book/", views.book, name="book"),
    path("availability/", views.availability, name="availability"),
    path("suburb-list/", views.suburb_list, name="suburb_list"),
    path("booking/<uuid:token>/", views.booking_done, name="booking_done"),
    path("services/", views.services, name="services"),
    path("services/<slug:slug>/", views.service, name="service"),
    path("prices/", views.prices, name="prices"),
    path("suburbs/", views.suburbs, name="suburbs"),
    path("suburbs/<slug:slug>/", views.suburb, name="suburb"),
    path("about/", views.about, name="about"),
    path("contact/", views.contact, name="contact"),
    path("questions/", views.questions, name="questions"),
    path("before-and-after/", views.photos, name="photos"),
    path("blog/", views.blog, name="blog"),
    path("blog/<slug:slug>/", views.post, name="post"),
    path("privacy/", views.privacy, name="privacy"),
    path("terms/", views.terms, name="terms"),
]
