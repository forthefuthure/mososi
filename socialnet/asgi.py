import os
from django.core.asgi import get_asgi_application
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.auth import AuthMiddlewareStack

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'socialnet.settings')

# First, initialize Django
django_asgi_app = get_asgi_application()

# Then import routing AFTER Django is ready
import chat.routing  # Chat app handles messaging, presence, notifications
import connection.routing  # Connection app only handles friend links (no chat)
import live_feed.routing

application = ProtocolTypeRouter({
    "http": django_asgi_app,
    "websocket": AuthMiddlewareStack(
        URLRouter(
            chat.routing.websocket_urlpatterns +  # Chat WebSockets (chat, presence, notifications)
            live_feed.routing.websocket_urlpatterns  # Live streaming WebSockets
        )
    ),
})
