import json
from channels.generic.websocket import AsyncWebsocketConsumer
from asgiref.sync import sync_to_async
from django.db.models import Count, Q
from .models import Message

class NotificationConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        if not self.scope["user"].is_authenticated:
            await self.close()
            return

        self.user = self.scope["user"]
        self.group_name = f"user_{self.user.id}"

        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

        # ✅ Send initial unread counts (total + per-user)
        total_unread, per_user_unread = await self.get_unread_info()

        await self.send(json.dumps({
            "type": "unread_count_update",
            "count": total_unread,
        }))

        # Also send per-user unread badge data (for messages.html)
        for username, count in per_user_unread.items():
            await self.send(json.dumps({
                "type": "user_unread_update",
                "username": username,
                "count": count,
            }))

    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(self.group_name, self.channel_name)

    @sync_to_async
    def get_unread_info(self):
        """Return both total and per-user unread counts."""
        user = self.user

        # total unread
        total_unread = Message.objects.filter(receiver=user, is_read=False).count()

        # per-user unread breakdown
        per_user_unread = dict(
            Message.objects.filter(receiver=user, is_read=False)
            .values_list("sender__username")
            .annotate(count=Count("id"))
        )

        return total_unread, per_user_unread

    async def unread_count_update(self, event):
        """Handle unread count updates from ChatConsumer."""
        total_unread = event.get("count", 0)
        
        # ✅ Send global unread badge update (header)
        await self.send(json.dumps({
            "type": "unread_count_update",
            "count": total_unread,
        }))

    async def chat_list_update(self, event):
        """Handle real-time chat list reordering/updates."""
        await self.send(json.dumps({
            "type": "chat_list_update",
            "username": event.get("username"),
            "full_name": event.get("full_name"),
            "profile_picture": event.get("profile_picture"),
            "last_message": event.get("last_message"),
            "timestamp": event.get("timestamp"),
            "user_unread_count": event.get("user_unread_count", 0),
            "total_unread_count": event.get("count", 0) # also update total
        }))

    async def general_notification(self, event):
        """Handle generic system notifications (likes, mentions, etc)."""
        await self.send(json.dumps({
            "type": "notification",
            "id": event.get("id"),
            "sender": event.get("sender"),
            "sender_avatar": event.get("sender_avatar"),
            "text": event.get("text"),
            "url": event.get("url"),
            "timestamp": event.get("timestamp"),
            "unread_count": event.get("unread_count", 0)
        }))
