from django.urls import path

from .views import webhook,test

urlpatterns = [
    path("webhook/", webhook, name="webhook"),
    path("", test, name="test"),
]