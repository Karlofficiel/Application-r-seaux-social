import os
from django.core.asgi import get_asgi_application
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")
django_application = get_asgi_application()
from channels.auth import AuthMiddlewareStack
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.security.websocket import AllowedHostsOriginValidator
from messaging.routing import websocket_urlpatterns as message_routes
from notifications.routing import websocket_urlpatterns as notification_routes
application = ProtocolTypeRouter({"http": django_application, "websocket": AllowedHostsOriginValidator(AuthMiddlewareStack(URLRouter(message_routes+notification_routes)))})
