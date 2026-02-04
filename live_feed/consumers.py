"""
WebSocket consumers for live_feed real-time events.

Handles:
- Camera switch requests from operators to directors
- Session status updates (start/end)
- Viewer count updates
"""
import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth.models import User
from django.contrib.contenttypes.models import ContentType
from asgiref.sync import sync_to_async


class LiveSessionConsumer(AsyncWebsocketConsumer):
    """
    WebSocket consumer for live session events.
    
    Each user joins:
    1. Session room group - for session-wide events
    2. Director group - if they are the director (for camera requests)
    """
    
    async def connect(self):
        self.session_id = self.scope['url_route']['kwargs']['session_id']
        self.user = self.scope['user']
        
        if not self.user.is_authenticated:
            await self.close()
            return
        
        # Everyone joins the session room
        self.session_group = f"live_session_{self.session_id}"
        await self.channel_layer.group_add(self.session_group, self.channel_name)
        
        # Check if user is director and join director group
        session = await self.get_session()
        if session:
            is_director = await self.is_director(session)
            if is_director:
                self.director_group = f"live_session_{self.session_id}_director"
                await self.channel_layer.group_add(self.director_group, self.channel_name)
        
        await self.accept()
        
        # Send current session state
        if session:
            await self.send(text_data=json.dumps({
                'type': 'session_state',
                'active_camera': session.active_camera,
                'is_active': session.is_active,
            }))
    
    async def disconnect(self, close_code):
        # Leave session group
        await self.channel_layer.group_discard(self.session_group, self.channel_name)
        
        # Leave director group if applicable
        if hasattr(self, 'director_group'):
            await self.channel_layer.group_discard(self.director_group, self.channel_name)
    
    async def receive(self, text_data):
        """Handle incoming messages from clients."""
        data = json.loads(text_data)
        event_type = data.get('type')
        
        if event_type == 'camera_request':
            # Camera operator requests to go live
            await self.handle_camera_request(data)
        elif event_type == 'approve_camera':
            # Director approves camera request
            await self.handle_approve_camera(data)
    
    async def handle_camera_request(self, data):
        """
        Camera operator requests to switch to their feed.
        Sends notification to director.
        """
        session = await self.get_session()
        if not session:
            return
        
        # Verify user is a camera operator
        is_operator = await self.is_camera_operator(session)
        if not is_operator:
            await self.send(text_data=json.dumps({
                'type': 'error',
                'message': 'Only camera operators can request to go live'
            }))
            return
        
        # Create notification for director
        await self.create_camera_request_notification(session)
        
        # Send real-time notification to director
        director_group = f"live_session_{self.session_id}_director"
        await self.channel_layer.group_send(
            director_group,
            {
                'type': 'camera_request_notification',
                'operator_id': self.user.id,
                'operator_username': self.user.username,
                'operator_name': self.user.get_full_name() or self.user.username,
                'message': data.get('message', ''),
            }
        )
        
        # Confirm to the operator
        await self.send(text_data=json.dumps({
            'type': 'camera_request_sent',
            'message': 'Your request to go live has been sent to the director'
        }))
    
    async def handle_approve_camera(self, data):
        """Director approves a camera operator's request."""
        session = await self.get_session()
        if not session:
            return
        
        is_director = await self.is_director(session)
        if not is_director:
            await self.send(text_data=json.dumps({
                'type': 'error',
                'message': 'Only the director can approve camera requests'
            }))
            return
        
        operator_id = data.get('operator_id')
        if operator_id:
            # Broadcast camera switch to all in session
            await self.channel_layer.group_send(
                self.session_group,
                {
                    'type': 'camera_switched',
                    'active_camera': str(operator_id),
                }
            )
    
    # --- Event handlers for group messages ---
    
    async def camera_request_notification(self, event):
        """Send camera request notification to director."""
        await self.send(text_data=json.dumps({
            'type': 'camera_request',
            'operator_id': event['operator_id'],
            'operator_username': event['operator_username'],
            'operator_name': event['operator_name'],
            'message': event.get('message', ''),
        }))
    
    async def camera_switched(self, event):
        """Broadcast camera switch to all participants."""
        await self.send(text_data=json.dumps({
            'type': 'camera_switched',
            'active_camera': event['active_camera'],
        }))
    
    async def session_ended(self, event):
        """Broadcast session end to all participants."""
        await self.send(text_data=json.dumps({
            'type': 'session_ended',
            'redirect_url': event.get('redirect_url', '/feed/live/channels/'),
        }))
    
    # --- Database helper methods ---
    
    @database_sync_to_async
    def get_session(self):
        from .models import LiveSession
        try:
            return LiveSession.objects.select_related('channel', 'director', 'host').get(id=self.session_id)
        except LiveSession.DoesNotExist:
            return None
    
    @database_sync_to_async
    def is_director(self, session):
        if session.director_id == self.user.id:
            return True
        if session.channel and session.channel.owner_id == self.user.id:
            return True
        return False
    
    @database_sync_to_async
    def is_camera_operator(self, session):
        if session.host_id == self.user.id:
            return True
        return session.camera_operators.filter(id=self.user.id).exists()
    
    @database_sync_to_async
    def create_camera_request_notification(self, session):
        from notifications.models import Notification
        
        # Determine the director (session director or channel owner)
        director = session.director
        if session.channel and session.channel.owner:
            director = session.channel.owner
        
        if not director or director.id == self.user.id:
            return None
        
        # Get content type for LiveSession
        content_type = ContentType.objects.get_for_model(session)
        
        # Create notification
        notification = Notification.objects.create(
            recipient=director,
            sender=self.user,
            notification_type='camera_request',
            content_type=content_type,
            object_id=session.id,
        )
        return notification
