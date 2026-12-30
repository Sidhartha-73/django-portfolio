from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("media/<str:folder>/<str:filename>", views.public_image, name="public_image"),
]
