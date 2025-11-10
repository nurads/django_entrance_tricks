from django.urls import path

from .views import test, webhook

urlpatterns = [
    path("webhook/", webhook, name="webhook"),
    path("", test, name="test"),
]
