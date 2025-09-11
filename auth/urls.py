from django.urls import path
from channels.routing import URLRouter
from rest_framework.routers import DefaultRouter
from .views import AuthViewset, DeviceViewset
from .consumers import *

router = DefaultRouter()
# Register Viewsets here

router.register(r"", AuthViewset, basename="auth")
router.register(r"device", DeviceViewset, basename="device")


urlpatterns = router.urls + []

auth_router = URLRouter([path("test/", TestConsumer.as_asgi())])
