from django.urls import re_path
from . import consumers_chat, consumers_notifications , consumers_presence

websocket_urlpatterns = [
    re_path(r"ws/chat/(?P<username>\w+)/?$", consumers_chat.ChatConsumer.as_asgi()),
    re_path(r"ws/notifications/?$", consumers_notifications.NotificationConsumer.as_asgi()),
    re_path(r"ws/presence/?$", consumers_presence.PresenceConsumer.as_asgi()),
]
