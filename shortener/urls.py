from django.urls import path
from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("health/live", views.health_live, name="health-live"),
    path("new-link/", views.new_link, name="new-link"),
    path("<str:code>", views.url_redirect, name="redirection"),
]
