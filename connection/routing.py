"""
Connection App WebSocket Routing
Note: Chat, Presence, and Notification consumers have been moved to the 'chat' app.
This file is kept for potential future WebSocket features in the connection app.
"""

from django.urls import re_path

# All WebSocket consumers have been moved to chat app
# This file is intentionally empty but kept for future use

websocket_urlpatterns = [
    # Future connection-specific WebSocket routes can be added here
    # e.g., real-time friend request notifications (separate from chat)
]
