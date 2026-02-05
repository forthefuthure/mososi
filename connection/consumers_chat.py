"""
ChatConsumer — handles:
💬 Real-time chat messaging
✍️ Typing indicators
📩 Unread message badges
✅ Message read receipts
"""

import json
import html
from channels.generic.websocket import AsyncWebsocketConsumer
from django.contrib.auth.models import User
from .models import Message, Link
from asgiref.sync import sync_to_async
from django.utils import timezone
from django.db.models import Q


class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        """Handle WebSocket connection."""
        # Get the other user from URL
        self.username = self.scope['url_route']['kwargs']['username']
        self.user = self.scope.get('user')
        
        # Reject if not authenticated
        if not self.user or not self.user.is_authenticated:
            await self.close(code=4001)
            return
        
        # Try to get the other user
        try:
            self.other_user = await sync_to_async(User.objects.get)(username=self.username)
        except User.DoesNotExist:
            await self.close(code=4004)  # User not found
            return
        
        # Verify users are linked (accepted friendship)
        is_linked = await self.check_users_linked()
        if not is_linked:
            await self.close(code=4003)  # Not authorized
            return
        
        # Create a unique room name for this conversation
        user_ids = sorted([self.user.id, self.other_user.id])
        self.room_name = f"chat_{user_ids[0]}_{user_ids[1]}"
        self.room_group_name = f"chat_{self.room_name}"
        
        # Join chat room group
        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        
        # Join personal notification group (for unread badge updates)
        self.user_group_name = f"user_{self.user.id}"
        await self.channel_layer.group_add(self.user_group_name, self.channel_name)
        
        await self.accept()

    @sync_to_async
    def check_users_linked(self):
        """Check if the two users have an accepted link (friendship)."""
        return Link.objects.filter(
            Q(sender=self.user, receiver=self.other_user) |
            Q(sender=self.other_user, receiver=self.user),
            status='accepted'
        ).exists()

    async def disconnect(self, close_code):
        """Handle WebSocket disconnection."""
        # Leave both chat and personal groups
        if hasattr(self, 'room_group_name'):
            await self.channel_layer.group_discard(self.room_group_name, self.channel_name)
        if hasattr(self, 'user_group_name'):
            await self.channel_layer.group_discard(self.user_group_name, self.channel_name)

    async def receive(self, text_data):
        """Handle incoming WebSocket messages."""
        try:
            data = json.loads(text_data)
        except json.JSONDecodeError:
            await self.send_error("Invalid JSON")
            return
        
        event_type = data.get("type", "chat_message")
        
        # Handle different message types
        if "message" in data:
            await self.handle_chat_message(data)
        elif event_type == "typing":
            await self.handle_typing()
        elif event_type == "stop_typing":
            await self.handle_stop_typing()
        elif event_type == "mark_read":
            await self.handle_mark_read()
    
    async def send_error(self, message):
        """Send error message to client."""
        await self.send(text_data=json.dumps({
            "type": "error",
            "message": message
        }))
    
    async def handle_chat_message(self, data):
        """Handle incoming chat message."""
        message_text = data.get("message", "").strip()
        temp_id = data.get("temp_id")  # Client-side temporary ID for optimistic UI
        
        # Validate message
        if not message_text:
            await self.send_error("Message cannot be empty")
            return
        
        if len(message_text) > 2000:
            await self.send_error("Message too long (max 2000 characters)")
            return
        
        # Escape HTML to prevent XSS
        safe_message = html.escape(message_text)
        
        # Save message to database
        msg_obj = await sync_to_async(Message.objects.create)(
            sender=self.user,
            receiver=self.other_user,
            content=safe_message
        )
        
        # Broadcast message to both users in the room
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "chat_message",
                "sender": self.user.username,
                "message": safe_message,
                "timestamp": timezone.localtime(msg_obj.created_at).strftime("%I:%M %p"),
                "created_at": msg_obj.created_at.isoformat(),
                "id": msg_obj.id,
                "temp_id": temp_id,
            }
        )
        
        # Send notification to receiver about new message
        await self.send_unread_notification(msg_obj)
    
    @sync_to_async
    def get_unread_counts(self):
        """Get unread message counts."""
        unread_total = Message.objects.filter(
            receiver=self.other_user,
            is_read=False
        ).count()
        
        unread_from_sender = Message.objects.filter(
            receiver=self.other_user,
            sender=self.user,
            is_read=False
        ).count()
        
        return unread_total, unread_from_sender
    
    @sync_to_async
    def get_sender_profile_pic(self):
        """Get sender's profile picture URL."""
        try:
            return self.user.profile.get_profile_picture_url()
        except Exception:
            return '/static/images/default-avatar.png'
    
    async def send_unread_notification(self, msg_obj):
        """Send unread count notification to the receiver."""
        unread_total, unread_from_sender = await self.get_unread_counts()
        sender_pic = await self.get_sender_profile_pic()
        
        await self.channel_layer.group_send(
            f"user_{self.other_user.id}",
            {
                "type": "chat_list_update",
                "count": unread_total,
                "sender_id": self.user.id,
                "username": self.user.username,
                "full_name": await sync_to_async(lambda: self.user.get_full_name() or self.user.username)(),
                "profile_picture": sender_pic,
                "last_message": msg_obj.content[:50],
                "timestamp": timezone.localtime(msg_obj.created_at).strftime("%I:%M %p"),
                "user_unread_count": unread_from_sender,
            }
        )
    
    async def handle_typing(self):
        """Handle typing indicator start."""
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "show_typing",
                "username": self.user.username,
            }
        )
    
    async def handle_stop_typing(self):
        """Handle typing indicator stop."""
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "hide_typing",
                "username": self.user.username,
            }
        )
    
    async def handle_mark_read(self):
        """Mark all messages from other user as read."""
        # Update database
        await sync_to_async(
            Message.objects.filter(
                receiver=self.user,
                sender=self.other_user,
                is_read=False
            ).update
        )(is_read=True)
        
        # Get new unread count
        unread_total = await sync_to_async(
            Message.objects.filter(receiver=self.user, is_read=False).count
        )()
        
        # Update self (clear badge for this chat)
        await self.channel_layer.group_send(
            f"user_{self.user.id}",
            {
                "type": "unread_count_update",
                "count": unread_total,
                "username": self.other_user.username,
                "user_unread_count": 0,
            }
        )
        
        # Notify the other user that their messages were read (seen)
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                "type": "messages_seen",
                "reader": self.user.username,
            }
        )

    # ===== Group event handlers =====
    
    async def chat_message(self, event):
        """Broadcast chat message to connected clients."""
        await self.send(text_data=json.dumps({
            "type": "chat_message",
            "sender": event["sender"],
            "message": event["message"],
            "timestamp": event["timestamp"],
            "created_at": event["created_at"],
            "id": event.get("id"),
            "temp_id": event.get("temp_id"),
        }))

    async def show_typing(self, event):
        """Show typing indicator."""
        await self.send(text_data=json.dumps({
            "type": "show_typing",
            "username": event["username"],
        }))

    async def hide_typing(self, event):
        """Hide typing indicator."""
        await self.send(text_data=json.dumps({
            "type": "hide_typing",
            "username": event["username"],
        }))

    async def messages_seen(self, event):
        """Broadcast that messages have been read."""
        await self.send(text_data=json.dumps({
            "type": "messages_seen",
            "reader": event["reader"],
        }))

    async def unread_count_update(self, event):
        """Update unread badge count."""
        await self.send(text_data=json.dumps({
            "type": "unread_count_update",
            "count": event.get("count", 0),
            "username": event.get("username"),
            "user_unread_count": event.get("user_unread_count", 0),
        }))
    
    async def chat_list_update(self, event):
        """Update chat list in messages view."""
        await self.send(text_data=json.dumps({
            "type": "chat_list_update",
            "count": event.get("count", 0),
            "sender_id": event.get("sender_id"),
            "username": event.get("username"),
            "full_name": event.get("full_name"),
            "profile_picture": event.get("profile_picture"),
            "last_message": event.get("last_message"),
            "timestamp": event.get("timestamp"),
            "user_unread_count": event.get("user_unread_count", 0),
        }))
