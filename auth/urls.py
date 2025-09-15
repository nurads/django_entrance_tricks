from channels.routing import URLRouter
from django.urls import path
from rest_framework.routers import DefaultRouter

from .consumers import *
from .views import AuthViewset, DeviceViewset

router = DefaultRouter()
# Register Viewsets here

router.register(r"", AuthViewset, basename="auth")
router.register(r"device", DeviceViewset, basename="device")


urlpatterns = router.urls + []

auth_router = URLRouter([path("test/", TestConsumer.as_asgi())])
