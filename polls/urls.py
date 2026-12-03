from django.urls import path

from . import api, views

urlpatterns = [
    path("", views.home, name="home"),
    path("poll/new/", views.poll_new, name="poll_new"),
    path("poll/<int:pk>/", views.poll_detail, name="poll_detail"),
    path("poll/<int:pk>/delete/", views.poll_delete, name="poll_delete"),
    path("poll/<int:pk>/close/", views.poll_close, name="poll_close"),
    path("me/", views.my_polls, name="my_polls"),
    path("api/poll/<int:pk>/vote/", api.poll_vote, name="api_poll_vote"),
    path("api/poll/<int:pk>/results/", api.poll_results, name="api_poll_results"),
]
