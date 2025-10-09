import os

from channels.auth import AuthMiddlewareStack
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.security.websocket import AllowedHostsOriginValidator

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")
from django.core.asgi import get_asgi_application
from django.urls import path

from auth.urls import auth_router

asgi_app = get_asgi_application()

app = ProtocolTypeRouter(
    {
        # Django's ASGI application to handle traditional HTTP requests
        "http": asgi_app,
        # WebSocket chat handler
        "websocket": AllowedHostsOriginValidator(
            URLRouter(
                [
                    path("test/", auth_router),
                    path(
                        "dev",
                        AuthMiddlewareStack(
                            URLRouter(
                                [
                                    path("auth/", auth_router),
                                ]
                            )
                        ),
                    ),
                ]
            )
        ),
    }
)
