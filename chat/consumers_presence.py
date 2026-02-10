"""
Presence Consumer
Tracks online/offline status of users for real-time presence indicators.
"""

import json
from channels.generic.websocket import AsyncWebsocketConsumer
from asgiref.sync import sync_to_async
from channels.db import database_sync_to_async
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.cache import cache


class PresenceConsumer(AsyncWebsocketConsumer):
    """
    WebSocket consumer for tracking user presence (online/offline).
    Connects to a global presence group and broadcasts status changes.
    """
    
    # Cache timeout for presence (5 minutes)
    PRESENCE_TIMEOUT = 300
    
    async def connect(self):
        """Handle WebSocket connection."""
        self.user = self.scope.get('user')
        
        # Reject if not authenticated
        if not self.user or not self.user.is_authenticated:
            await self.close(code=4001)
            return
        
        # Join user's personal presence group
        self.user_group = f"presence_{self.user.id}"
        await self.channel_layer.group_add(self.user_group, self.channel_name)
        
        # Join global presence group for broadcasting
        self.global_group = "presence_global"
        await self.channel_layer.group_add(self.global_group, self.channel_name)
        
        # Mark user as online
        await self.set_online(True)
        
        await self.accept()
        
        # Broadcast online status
        await self.broadcast_presence(True)
    
    async def disconnect(self, code):
        """Handle WebSocket disconnection."""
        if hasattr(self, 'user') and self.user and self.user.is_authenticated:
            # Mark user as offline
            await self.set_online(False)
            
            # Broadcast offline status
            await self.broadcast_presence(False)
            
            # Leave groups
            if hasattr(self, 'user_group'):
                await self.channel_layer.group_discard(self.user_group, self.channel_name)
            if hasattr(self, 'global_group'):
                await self.channel_layer.group_discard(self.global_group, self.channel_name)
    
    async def receive(self, text_data=None, bytes_data=None):
        """Handle incoming messages (heartbeat/ping)."""
        if not text_data:
            return
        
        try:
            data = json.loads(text_data)
        except json.JSONDecodeError:
            return
        
        message_type = data.get('type')
        
        if message_type == 'ping':
            # Update last seen time
            await self.set_online(True)
            await self.send(text_data=json.dumps({'type': 'pong'}))
        
        elif message_type == 'check_presence':
            # Check if specific users are online
            user_ids = data.get('user_ids', [])
            if user_ids and isinstance(user_ids, list):
                statuses = await self.check_users_presence(user_ids)
                await self.send(text_data=json.dumps({
                    'type': 'presence_status',
                    'statuses': statuses
                }))
    
    async def set_online(self, is_online):
        """Set user's online status in cache."""
        cache_key = f"user_online_{self.user.id}"
        if is_online:
            await sync_to_async(cache.set)(cache_key, timezone.now().isoformat(), self.PRESENCE_TIMEOUT)
        else:
            await sync_to_async(cache.delete)(cache_key)
    
    @database_sync_to_async
    def check_users_presence(self, user_ids):
        """Check presence status for multiple users."""
        statuses = {}
        for user_id in user_ids[:50]:  # Limit to 50 users
            cache_key = f"user_online_{user_id}"
            last_seen = cache.get(cache_key)
            statuses[user_id] = {
                'online': last_seen is not None,
                'last_seen': last_seen
            }
        return statuses
    
    async def broadcast_presence(self, is_online):
        """Broadcast presence change to relevant users."""
        # Get user's connections
        connected_user_ids = await self.get_connected_user_ids()
        
        # Send to each connected user's presence group
        for user_id in connected_user_ids:
            await self.channel_layer.group_send(
                f"presence_{user_id}",
                {
                    'type': 'presence_update',
                    'user_id': self.user.id,
                    'username': self.user.username,
                    'online': is_online,
                    'timestamp': timezone.now().isoformat(),
                }
            )
    
    @database_sync_to_async
    def get_connected_user_ids(self):
        """Get IDs of all users connected to this user."""
        from connection.models import Link
        from django.db.models import Q
        
        links = Link.objects.filter(
            Q(sender=self.user) | Q(receiver=self.user),
            status='accepted'
        ).values_list('sender_id', 'receiver_id')
        
        user_ids = set()
        for sender_id, receiver_id in links:
            if sender_id != self.user.id:
                user_ids.add(sender_id)
            if receiver_id != self.user.id:
                user_ids.add(receiver_id)
        
        return list(user_ids)
    
    # Group event handlers
    
    async def presence_update(self, event):
        """Send presence update to client."""
        await self.send(text_data=json.dumps({
            'type': 'presence',
            'user_id': event['user_id'],
            'username': event['username'],
            'online': event['online'],
            'timestamp': event['timestamp'],
        }))
