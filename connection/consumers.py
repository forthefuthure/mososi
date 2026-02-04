# consumers.py
import json
from channels.generic.websocket import AsyncWebsocketConsumer
from django.contrib.auth.models import User
from .models import Message
from asgiref.sync import sync_to_async
from django.utils import timezone


class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        # 👤 Identify users
        self.username = self.scope['url_route']['kwargs']['username']
        self.other_user = await sync_to_async(User.objects.get)(username=self.username)
        self.room_name = f"chat_{min(self.scope['user'].id, self.other_user.id)}_{max(self.scope['user'].id, self.other_user.id)}"
        self.room_group_name = f"chat_{self.room_name}"

        # ✅ Join chat room group
        await self.channel_layer.group_add(self.room_group_name, self.channel_name)

        # ✅ Join personal notification group (for unread badge)
        self.user_group_name = f"user_{self.scope['user'].id}"
        await self.channel_layer.group_add(self.user_group_name, self.channel_name)

        await self.accept()

    async def disconnect(self, close_code):
        # Leave both chat and personal groups
        await self.channel_layer.group_discard(self.room_group_name, self.channel_name)
        await self.channel_layer.group_discard(self.user_group_name, self.channel_name)

    async def receive(self, text_data):
        """Handles incoming WebSocket messages."""
        data = json.loads(text_data)
        event_type = data.get("type", "chat_message")

        # 💬 Normal chat message
        if event_type == "chat_message":
            message_text = data["message"]
            sender = self.scope["user"]
            receiver = self.other_user

            msg_obj = await sync_to_async(Message.objects.create)(
                sender=sender,
                receiver=receiver,
                content=message_text
            )

            # ✅ Send chat message to both users
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    "type": "chat_message",
                    "sender": sender.username,
                    "message": msg_obj.content,
                    "timestamp": timezone.localtime(msg_obj.created_at).strftime("%I:%M %p"),
                    "created_at": msg_obj.created_at.isoformat(),
                }
            )

            # ✅ Notify receiver about unread message count (total + per-user)
            unread_total = await sync_to_async(Message.objects.filter(
                receiver=receiver,
                is_read=False
            ).count)()

            unread_with_sender = await sync_to_async(Message.objects.filter(
                receiver=receiver,
                sender=sender,
                is_read=False
            ).count)()

            await self.channel_layer.group_send(
                f"user_{receiver.id}",
                {
                    "type": "unread_count_update",
                    "count": unread_total,
                    "username": sender.username,
                    "user_unread_count": unread_with_sender,
                }
            )

        # ✍️ Typing started
        elif event_type == "typing":
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    "type": "show_typing",
                    "username": self.scope["user"].username,
                }
            )

        # ⏸️ Typing stopped
        elif event_type == "stop_typing":
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    "type": "hide_typing",
                    "username": self.scope["user"].username,
                }
            )

        # ✅ Mark all messages as read when chat is opened
        elif event_type == "mark_read":
            user = self.scope["user"]
            await sync_to_async(Message.objects.filter(
                receiver=user, sender=self.other_user, is_read=False
            ).update)(is_read=True)

            unread_total = await sync_to_async(Message.objects.filter(
                receiver=user, is_read=False
            ).count)()

            await self.channel_layer.group_send(
                f"user_{user.id}",
                {
                    "type": "unread_count_update",
                    "count": unread_total,
                    "username": self.other_user.username,
                    "user_unread_count": 0,  # reset partner count
                }
            )

    # --- Handlers for group events ---

    async def chat_message(self, event):
        """Broadcasts chat messages to connected clients."""
        await self.send(text_data=json.dumps({
            "type": "chat_message",
            "sender": event["sender"],
            "message": event["message"],
            "timestamp": event["timestamp"],
            "created_at": event["created_at"],
        }))

    async def show_typing(self, event):
        """Displays typing indicator."""
        await self.send(text_data=json.dumps({
            "type": "show_typing",
            "username": event["username"],
        }))

    async def hide_typing(self, event):
        """Hides typing indicator."""
        await self.send(text_data=json.dumps({
            "type": "hide_typing",
            "username": event["username"],
        }))

    # ✅ Unread badge updates handler (both total + per-user)
    async def unread_count_update(self, event):
        await self.send(text_data=json.dumps({
            "type": "unread_count_update",
            "count": event.get("count", 0),
            "username": event.get("username"),
            "user_unread_count": event.get("user_unread_count", 0),
        }))
