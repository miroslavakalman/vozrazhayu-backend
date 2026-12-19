from django.urls import path

from .api import rating

urlpatterns = [path("registry/rating/", rating)]
