"""
Notifications Consumer
Handles real-time notification updates for unread message counts and chat list updates.
"""

import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth.models import User
from django.db.models import Q, Count
from django.utils import timezone


class NotificationConsumer(AsyncWebsocketConsumer):
    """
    WebSocket consumer for chat notifications and unread counts.
    Broadcasts new message notifications and chat list updates.
    """
    
    async def connect(self):
        """Handle WebSocket connection."""
        self.user = self.scope.get('user')
        
        # Reject if not authenticated
        if not self.user or not self.user.is_authenticated:
            await self.close(code=4001)
            return
        
        # Join user's personal notification group
        self.user_group = f"user_{self.user.id}"
        await self.channel_layer.group_add(self.user_group, self.channel_name)
        
        await self.accept()
        
        # Send initial unread counts
        await self.send_unread_counts()
    
    async def disconnect(self, close_code):
        """Handle WebSocket disconnection."""
        if hasattr(self, 'user_group'):
            await self.channel_layer.group_discard(self.user_group, self.channel_name)
    
    async def receive(self, text_data=None, bytes_data=None):
        """Handle incoming messages."""
        if not text_data:
            return
        
        try:
            data = json.loads(text_data)
        except json.JSONDecodeError:
            return
        
        message_type = data.get('type')
        
        if message_type == 'get_unread':
            # Client requesting unread counts
            await self.send_unread_counts()
        
        elif message_type == 'mark_read':
            # Mark messages from a specific user as read
            username = data.get('username')
            if username:
                await self.mark_conversation_read(username)
                await self.send_unread_counts()
    
    async def send_unread_counts(self):
        """Send current unread message counts to client."""
        counts = await self.get_unread_counts()
        await self.send(text_data=json.dumps({
            'type': 'unread_counts',
            'total': counts['total'],
            'by_user': counts['by_user'],
        }))
    
    @database_sync_to_async
    def get_unread_counts(self):
        """Get unread message counts from database."""
        from .models import ChatMessage
        
        # Get unread messages grouped by sender
        unread = ChatMessage.objects.filter(
            receiver=self.user,
            is_read=False,
            is_hidden_receiver=False
        ).values('sender__id', 'sender__username').annotate(
            count=Count('id')
        )
        
        by_user = {}
        total = 0
        for item in unread:
            by_user[item['sender__username']] = item['count']
            total += item['count']
        
        return {
            'total': total,
            'by_user': by_user,
        }
    
    @database_sync_to_async
    def mark_conversation_read(self, username):
        """Mark all messages from a user as read."""
        from .models import ChatMessage
        
        try:
            sender = User.objects.get(username=username)
            ChatMessage.objects.filter(
                sender=sender,
                receiver=self.user,
                is_read=False
            ).update(is_read=True, read_at=timezone.now())
        except User.DoesNotExist:
            pass
    
    # Group event handlers (called when other consumers send to this user's group)
    
    async def chat_notification(self, event):
        """
        Handle new message notification from ChatConsumer.
        Sent when someone sends a message to this user.
        """
        await self.send(text_data=json.dumps({
            'type': 'new_message',
            'sender_id': event['sender_id'],
            'username': event['username'],
            'full_name': event.get('full_name', event['username']),
            'profile_picture': event.get('profile_picture', '/static/images/default-avatar.png'),
            'last_message': event['last_message'],
            'timestamp': event['timestamp'],
            'unread_count': event.get('unread_count', 1),
        }))
    
    async def message_read(self, event):
        """
        Handle notification that messages were read.
        Sent when the receiver reads messages.
        """
        await self.send(text_data=json.dumps({
            'type': 'messages_read',
            'reader': event['reader'],
            'conversation_with': event.get('conversation_with'),
        }))
    
    async def chat_list_update(self, event):
        """
        Handle chat list update (reorder conversations).
        """
        await self.send(text_data=json.dumps({
            'type': 'chat_list_update',
            'username': event['username'],
            'last_message': event['last_message'],
            'timestamp': event['timestamp'],
            'unread_count': event.get('unread_count', 0),
        }))
