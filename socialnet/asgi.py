import os
from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'socialnet.settings')

# First, initialize Django
django_asgi_app = get_asgi_application()

# Then import routing AFTER Django is ready
import connection.routing

application = ProtocolTypeRouter({
    "http": django_asgi_app,
    "websocket": AuthMiddlewareStack(
        URLRouter(
            connection.routing.websocket_urlpatterns
        )
    ),
})
