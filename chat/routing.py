"""
Chat WebSocket URL Configuration
"""

from django.urls import re_path
from . import consumers
from . import consumers_presence
from . import consumers_notifications

websocket_urlpatterns = [
    # Chat room WebSocket (per-user chat)
    re_path(r"ws/chat/(?P<username>[\w.@+-]+)/?$", consumers.ChatConsumer.as_asgi()),
    
    # Presence tracking (online/offline status)
    re_path(r"ws/presence/?$", consumers_presence.PresenceConsumer.as_asgi()),
    
    # Notifications (unread counts, chat list updates)
    re_path(r"ws/notifications/?$", consumers_notifications.NotificationConsumer.as_asgi()),
]
