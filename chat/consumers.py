"""
Chat WebSocket Consumer
Handles real-time messaging, typing indicators, reactions, and attachments.
"""

import json
import html
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth.models import User
from django.utils import timezone
from django.db.models import Q

from .models import ChatMessage, MessageAttachment, MessageReaction, MessageRequest


class ChatConsumer(AsyncWebsocketConsumer):
    """
    WebSocket consumer for real-time chat functionality.
    """
    
    async def connect(self):
        """Handle WebSocket connection."""
        self.username = self.scope['url_route']['kwargs']['username']
        self.user = self.scope.get('user')
        
        # Reject if not authenticated
        if not self.user or not self.user.is_authenticated:
            await self.close(code=4001)
            return
        
        # Get the other user
        try:
            self.other_user = await self.get_user(self.username)
        except User.DoesNotExist:
            await self.close(code=4004)
            return
        
        # Verify users can message each other
        if not await self.check_can_message():
            await self.close(code=4003)
            return
        
        # Create unique room name
        user_ids = sorted([self.user.id, self.other_user.id])
        self.room_name = f"chat_{user_ids[0]}_{user_ids[1]}"
        self.room_group_name = f"chat_{self.room_name}"
        
        # Join chat room group
        await self.channel_layer.group_add(self.room_group_name, self.channel_name)
        
        # Join personal notification group
        self.user_group_name = f"user_{self.user.id}"
        await self.channel_layer.group_add(self.user_group_name, self.channel_name)
        
        await self.accept()
        
        # Notify other user that we're online
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'user_status',
                'username': self.user.username,
                'is_online': True,
            }
        )
    
    @database_sync_to_async
    def get_user(self, username):
        return User.objects.get(username=username)
    
    @database_sync_to_async
    def check_can_message(self):
        """
        Check if users can message each other based on message request system.
        Returns True if:
        - There's an accepted message request (in either direction)
        - They have an existing conversation (in either direction)
        """
        # Check if there's an accepted message request in either direction
        has_accepted_request = MessageRequest.objects.filter(
            Q(sender=self.user, receiver=self.other_user) |
            Q(sender=self.other_user, receiver=self.user),
            status='accepted'
        ).exists()
        
        if has_accepted_request:
            return True
        
        # Check if either user has sent messages to the other (existing conversation)
        has_conversation = ChatMessage.objects.filter(
            Q(sender=self.user, receiver=self.other_user) |
            Q(sender=self.other_user, receiver=self.user)
        ).exists()
        
        return has_conversation
    
    async def disconnect(self, code):
        """Handle WebSocket disconnection."""
        # Notify other user that we're offline
        if hasattr(self, 'room_group_name'):
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'user_status',
                    'username': self.user.username,
                    'is_online': False,
                }
            )
            await self.channel_layer.group_discard(self.room_group_name, self.channel_name)
        if hasattr(self, 'user_group_name'):
            await self.channel_layer.group_discard(self.user_group_name, self.channel_name)
    
    async def receive(self, text_data=None, bytes_data=None):
        """Handle incoming WebSocket messages."""
        if not text_data:
            return
        
        try:
            data = json.loads(text_data)
        except json.JSONDecodeError:
            await self.send_error("Invalid JSON")
            return
        
        event_type = data.get('type', 'message')
        
        handlers = {
            'message': self.handle_message,
            'typing': self.handle_typing,
            'stop_typing': self.handle_stop_typing,
            'mark_read': self.handle_mark_read,
            'reaction': self.handle_reaction,
            'remove_reaction': self.handle_remove_reaction,
            'delete_message': self.handle_delete_message,
        }
        
        handler = handlers.get(event_type)
        if handler:
            await handler(data)
    
    async def send_error(self, message):
        """Send error message to client."""
        await self.send(text_data=json.dumps({
            'type': 'error',
            'message': message
        }))
    
    # ===== MESSAGE HANDLING =====
    
    async def handle_message(self, data):
        """Handle sending a new message."""
        content = data.get('content', '').strip()
        attachments = data.get('attachments', [])
        reply_to_id = data.get('reply_to')
        temp_id = data.get('temp_id')
        
        # Validate
        if not content and not attachments:
            await self.send_error("Message cannot be empty")
            return
        
        if content and len(content) > 2000:
            await self.send_error("Message too long")
            return
        
        # Escape HTML
        safe_content = html.escape(content) if content else ''
        
        # Save message
        message = await self.save_message(safe_content, attachments, reply_to_id)
        
        # Format attachments for broadcast
        attachments_data = await self.get_attachments_data(message)
        
        # Broadcast to room
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'chat_message',
                'id': message.id,
                'uuid': str(message.uuid),
                'sender': self.user.username,
                'content': safe_content,
                'attachments': attachments_data,
                'timestamp': timezone.localtime(message.created_at).strftime('%I:%M %p'),
                'created_at': message.created_at.isoformat(),
                'temp_id': temp_id,
                'reply_to': reply_to_id,
            }
        )
        
        # Notify receiver
        await self.send_notification(message)
    
    @database_sync_to_async
    def save_message(self, content, attachments_data, reply_to_id):
        """Save message and attachments to database."""
        reply_to = None
        if reply_to_id:
            try:
                reply_to = ChatMessage.objects.get(id=reply_to_id)
            except ChatMessage.DoesNotExist:
                pass
        
        message = ChatMessage.objects.create(
            sender=self.user,
            receiver=self.other_user,
            content=content,
            reply_to=reply_to
        )
        
        # Create attachments
        for att_data in attachments_data:
            MessageAttachment.objects.create(
                message=message,
                attachment_type=att_data.get('type', 'document'),
                cloudinary_url=att_data.get('url', ''),
                original_filename=att_data.get('filename', 'file'),
                file_size=att_data.get('size', 0),
                duration=att_data.get('duration'),
            )
        
        return message
    
    @database_sync_to_async
    def get_attachments_data(self, message):
        """Get formatted attachment data for a message."""
        attachments = []
        for att in message.attachments.all():
            attachments.append({
                'id': att.id,
                'type': att.attachment_type,
                'url': att.get_url(),
                'filename': att.original_filename,
                'size': att.get_human_size(),
                'icon': att.get_icon_class(),
                'duration': att.duration,
            })
        return attachments
    
    async def send_notification(self, message):
        """Send notification to receiver about new message."""
        unread_count = await self.get_unread_count()
        profile_pic = await self.get_profile_pic()
        full_name = await self.get_full_name()
        
        await self.channel_layer.group_send(
            f"user_{self.other_user.id}",
            {
                'type': 'chat_notification',
                'sender_id': self.user.id,
                'username': self.user.username,
                'full_name': full_name,
                'profile_picture': profile_pic,
                'last_message': message.content[:50] if message.content else '[Attachment]',
                'timestamp': timezone.localtime(message.created_at).strftime('%I:%M %p'),
                'unread_count': unread_count,
            }
        )
    
    @database_sync_to_async
    def get_unread_count(self):
        return ChatMessage.objects.filter(
            receiver=self.other_user,
            sender=self.user,
            is_read=False
        ).count()
    
    @database_sync_to_async
    def get_profile_pic(self):
        try:
            return self.user.profile.get_profile_picture_url()
        except Exception:
            return '/static/images/default-avatar.png'
    
    @database_sync_to_async
    def get_full_name(self):
        return self.user.get_full_name() or self.user.username
    
    # ===== TYPING INDICATORS =====
    
    async def handle_typing(self, data):
        """Handle typing indicator start."""
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'typing_indicator',
                'username': self.user.username,
                'is_typing': True,
            }
        )
    
    async def handle_stop_typing(self, data):
        """Handle typing indicator stop."""
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'typing_indicator',
                'username': self.user.username,
                'is_typing': False,
            }
        )
    
    # ===== READ RECEIPTS =====
    
    async def handle_mark_read(self, data):
        """Mark messages as read."""
        await self.mark_messages_read()
        
        # Notify sender that messages were read
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'messages_read',
                'reader': self.user.username,
            }
        )
    
    @database_sync_to_async
    def mark_messages_read(self):
        ChatMessage.objects.filter(
            sender=self.other_user,
            receiver=self.user,
            is_read=False
        ).update(is_read=True, read_at=timezone.now())
    
    # ===== REACTIONS =====
    
    async def handle_reaction(self, data):
        """Handle adding a reaction to a message."""
        message_id = data.get('message_id')
        emoji = data.get('emoji')
        
        if not message_id or not emoji:
            return
        
        reaction_data = await self.add_reaction(message_id, emoji)
        
        if reaction_data:
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'reaction_update',
                    'message_id': message_id,
                    'user': self.user.username,
                    'emoji': emoji,
                    'action': 'add',
                    'summary': reaction_data['summary'],
                }
            )
    
    @database_sync_to_async
    def add_reaction(self, message_id, emoji):
        try:
            message = ChatMessage.objects.get(id=message_id)
            
            # Verify user is part of conversation
            if self.user not in [message.sender, message.receiver]:
                return None
            
            # Validate emoji
            valid_emojis = [c[0] for c in MessageReaction.REACTION_CHOICES]
            if emoji not in valid_emojis:
                return None
            
            reaction, _ = MessageReaction.objects.update_or_create(
                message=message,
                user=self.user,
                defaults={'emoji': emoji}
            )
            
            return {
                'reaction': {
                    'emoji': reaction.emoji,
                    'display': reaction.get_emoji_display(),
                },
                'summary': message.get_reactions_summary(),
            }
        except ChatMessage.DoesNotExist:
            return None
    
    async def handle_remove_reaction(self, data):
        """Handle removing a reaction from a message."""
        message_id = data.get('message_id')
        
        if not message_id:
            return
        
        summary = await self.remove_reaction(message_id)
        
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'reaction_update',
                'message_id': message_id,
                'user': self.user.username,
                'action': 'remove',
                'summary': summary,
            }
        )
    
    @database_sync_to_async
    def remove_reaction(self, message_id):
        try:
            message = ChatMessage.objects.get(id=message_id)
            MessageReaction.objects.filter(
                message=message,
                user=self.user
            ).delete()
            return message.get_reactions_summary()
        except ChatMessage.DoesNotExist:
            return []
    
    # ===== DELETE MESSAGE =====
    
    async def handle_delete_message(self, data):
        """Broadcast message deletion to the other user in the room."""
        uuid = data.get('uuid', '')
        if not uuid:
            return
        
        # Broadcast to the room so the other user removes it from their DOM
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'message_deleted',
                'uuid': uuid,
                'sender': self.user.username,
            }
        )
    
    # ===== GROUP EVENT HANDLERS =====
    
    async def chat_message(self, event):
        """Broadcast chat message to clients."""
        await self.send(text_data=json.dumps({
            'type': 'message',
            'id': event['id'],
            'uuid': event.get('uuid', ''),
            'sender': event['sender'],
            'content': event['content'],
            'attachments': event.get('attachments', []),
            'timestamp': event['timestamp'],
            'created_at': event['created_at'],
            'temp_id': event.get('temp_id'),
            'reply_to': event.get('reply_to'),
        }))
    
    async def typing_indicator(self, event):
        """Broadcast typing indicator."""
        await self.send(text_data=json.dumps({
            'type': 'typing',
            'username': event['username'],
            'is_typing': event['is_typing'],
        }))
    
    async def messages_read(self, event):
        """Broadcast read receipt."""
        await self.send(text_data=json.dumps({
            'type': 'read',
            'reader': event['reader'],
        }))
    
    async def reaction_update(self, event):
        """Broadcast reaction update."""
        await self.send(text_data=json.dumps({
            'type': 'reaction',
            'message_id': event['message_id'],
            'user': event['user'],
            'emoji': event.get('emoji'),
            'action': event['action'],
            'summary': event['summary'],
        }))
    
    async def chat_notification(self, event):
        """Broadcast chat notification for chat list updates."""
        await self.send(text_data=json.dumps({
            'type': 'notification',
            'sender_id': event['sender_id'],
            'username': event['username'],
            'full_name': event['full_name'],
            'profile_picture': event['profile_picture'],
            'last_message': event['last_message'],
            'timestamp': event['timestamp'],
            'unread_count': event['unread_count'],
        }))
    
    async def user_status(self, event):
        """Broadcast user online/offline status."""
        await self.send(text_data=json.dumps({
            'type': 'user_status',
            'username': event['username'],
            'is_online': event['is_online'],
        }))
    
    async def message_deleted(self, event):
        """Broadcast message deletion to clients."""
        await self.send(text_data=json.dumps({
            'type': 'message_deleted',
            'uuid': event['uuid'],
            'sender': event['sender'],
        }))
