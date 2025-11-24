import os

from channels.auth import AuthMiddlewareStack
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.security.websocket import AllowedHostsOriginValidator
from django.core.asgi import get_asgi_application
from django.urls import path

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")

asgi_app = get_asgi_application()


class ProxyHeadersMiddleware:
    """
    ASGI middleware to handle proxy headers for HTTPS detection.
    This ensures build_absolute_uri generates HTTPS URLs when behind a reverse proxy.
    """

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        # Only process HTTP requests
        if scope["type"] == "http":
            headers = scope.get("headers", [])
            
            # Find X-Forwarded-Proto and X-Forwarded-Host headers
            forwarded_proto = None
            forwarded_host = None
            
            for key, value in headers:
                key_lower = key.lower()
                if key_lower == b"x-forwarded-proto":
                    forwarded_proto = value.decode("latin1").lower()
                elif key_lower == b"x-forwarded-host":
                    forwarded_host = value.decode("latin1")
            
            # Update scheme if X-Forwarded-Proto indicates HTTPS
            if forwarded_proto == "https":
                scope["scheme"] = "https"
            
            # Update host and server if X-Forwarded-Host is present
            if forwarded_host:
                # Update headers list - replace or add host header
                new_headers = []
                host_updated = False
                for key, value in headers:
                    if key.lower() == b"host":
                        new_headers.append((b"host", forwarded_host.encode("latin1")))
                        host_updated = True
                    else:
                        new_headers.append((key, value))
                
                if not host_updated:
                    new_headers.append((b"host", forwarded_host.encode("latin1")))
                
                scope["headers"] = new_headers
                
                # Update the server tuple
                if ":" in forwarded_host:
                    host, port = forwarded_host.rsplit(":", 1)
                    scope["server"] = (host, int(port))
                else:
                    scope["server"] = (forwarded_host, 443 if forwarded_proto == "https" else 80)

        return await self.app(scope, receive, send)


# Wrap the ASGI application with proxy headers middleware
asgi_app = ProxyHeadersMiddleware(asgi_app)


app = ProtocolTypeRouter(
    {
        # Django's ASGI application to handle traditional HTTP requests
        "http": asgi_app,
        # WebSocket chat handler
        "websocket": AllowedHostsOriginValidator(
            URLRouter(
                [
                    path(
                        "dev",
                        AuthMiddlewareStack(URLRouter([])),
                    ),
                ]
            )
        ),
    }
)
