from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("poll/new/", views.poll_new, name="poll_new"),
    path("poll/<int:pk>/", views.poll_detail, name="poll_detail"),
    path("poll/<int:pk>/delete/", views.poll_delete, name="poll_delete"),
    path("me/", views.my_polls, name="my_polls"),
]
