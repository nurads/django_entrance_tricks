from channels.routing import URLRouter
from django.urls import path
from rest_framework.routers import DefaultRouter

from .consumers import *
from .views import AgentRedemptionViewset, AgentViewset, AuthViewset, DeviceViewset

router = DefaultRouter()
# Register Viewsets here

router.register(r"", AuthViewset, basename="auth")
router.register(r"device", DeviceViewset, basename="device")
router.register(r"agent", AgentViewset, basename="agent")
router.register(
    r"agent/redemption", AgentRedemptionViewset, basename="agent-redemption"
)


urlpatterns = router.urls + []

auth_router = URLRouter([path("test/", TestConsumer.as_asgi())])
