from rest_framework import generics, permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from django.shortcuts import get_object_or_404
from django.db import transaction
from django.db.models import Q, Count, Prefetch
from django.conf import settings
from asgiref.sync import sync_to_async
from livekit import api
from livekit.api import UpdateRoomMetadataRequest
import json
import asyncio
from datetime import timedelta

from .models import LiveSession, Channel
from .serializers import LiveSessionSerializer, ChannelSerializer
from django.contrib.auth.models import User


class StandardResultsSetPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


class LiveSessionListAPIView(generics.ListAPIView):
    """Get all active live sessions"""
    queryset = LiveSession.objects.filter(is_active=True).select_related(
        'host', 'host__profile', 'channel', 'channel__owner', 'director'
    ).prefetch_related('camera_operators', 'channel__followers').order_by('-created_at')
    serializer_class = LiveSessionSerializer
    permission_classes = (permissions.IsAuthenticated,)
    pagination_class = StandardResultsSetPagination
    
    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context


class LiveSessionDetailAPIView(generics.RetrieveAPIView):
    """Get details of a specific live session"""
    queryset = LiveSession.objects.select_related(
        'host', 'host__profile', 'channel', 'channel__owner', 'director'
    ).prefetch_related('camera_operators', 'channel__followers')
    serializer_class = LiveSessionSerializer
    permission_classes = (permissions.IsAuthenticated,)
    
    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context


class ChannelListAPIView(generics.ListCreateAPIView):
    """List all channels or create a new channel"""
    serializer_class = ChannelSerializer
    permission_classes = (permissions.IsAuthenticated,)
    pagination_class = StandardResultsSetPagination
    
    def get_queryset(self):
        # Prefetch active sessions
        active_sessions_prefetch = Prefetch(
            'live_sessions',
            queryset=LiveSession.objects.filter(is_active=True).select_related('host', 'host__profile'),
            to_attr='active_sessions_list'
        )
        
        queryset = Channel.objects.prefetch_related(
            active_sessions_prefetch, 'owner', 'camera_operators', 'followers'
        ).annotate(follower_count=Count('followers'))
        
        # Filter by ownership or following
        filter_type = self.request.query_params.get('filter', None)
        if filter_type == 'owned':
            queryset = queryset.filter(owner=self.request.user)
        elif filter_type == 'following':
            queryset = queryset.filter(followers=self.request.user).exclude(owner=self.request.user)
        elif filter_type == 'other':
            queryset = queryset.exclude(
                Q(owner=self.request.user) | Q(followers=self.request.user)
            ).order_by('-follower_count', '-created_at')
        
        return queryset.order_by('-created_at')
    
    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context
    
    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class ChannelDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    """Get, update, or delete a channel"""
    queryset = Channel.objects.prefetch_related(
        'owner', 'camera_operators', 'followers'
    ).select_related('owner')
    serializer_class = ChannelSerializer
    permission_classes = (permissions.IsAuthenticated,)
    
    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context
    
    def get_queryset(self):
        return Channel.objects.filter(owner=self.request.user)


class FollowChannelAPIView(generics.GenericAPIView):
    """Follow or unfollow a channel"""
    permission_classes = (permissions.IsAuthenticated,)
    
    def post(self, request, channel_id):
        channel = get_object_or_404(Channel, id=channel_id)
        
        if channel.is_followed_by(request.user):
            channel.followers.remove(request.user)
            followed = False
        else:
            channel.followers.add(request.user)
            followed = True
        
        return Response({
            'success': True,
            'message': f"Channel {'followed' if followed else 'unfollowed'} successfully.",
            'data': {
                'followed': followed,
                'follower_count': channel.followers.count()
            }
        })


class CreateLiveSessionAPIView(generics.CreateAPIView):
    """Create a new live session for a channel with atomic transaction"""
    serializer_class = LiveSessionSerializer
    permission_classes = (permissions.IsAuthenticated,)
    
    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context
    
    @transaction.atomic
    def perform_create(self, serializer):
        channel_id = self.request.data.get('channel_id')
        channel = get_object_or_404(Channel.objects.select_for_update(), id=channel_id)
        
        # Check if user is channel owner
        if channel.owner != self.request.user:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("Only the channel owner can start a live session.")
        
        # Check if there's already an active session
        active_session = channel.get_active_session()
        if active_session:
            from rest_framework.exceptions import ValidationError
            raise ValidationError("A live session is already active for this channel.")
        
        title = self.request.data.get('title', '').strip()
        if not title:
            from rest_framework.exceptions import ValidationError
            raise ValidationError("Please provide a title for your stream.")
        
        # Create session
        session = serializer.save(
            channel=channel,
            host=self.request.user,
            title=title,
            is_active=True,
            director=self.request.user
        )
        
        # Add host as camera operator
        session.camera_operators.add(self.request.user)
        
        # Copy channel's camera operators to session
        for operator in channel.camera_operators.all():
            session.camera_operators.add(operator)
        
        # Ensure active_camera is set correctly
        if not session.active_camera:
            session.active_camera = str(self.request.user.id)
            session.save(update_fields=['active_camera'])


class EndLiveSessionAPIView(generics.GenericAPIView):
    """End a live session"""
    permission_classes = (permissions.IsAuthenticated,)
    
    def post(self, request, session_id):
        session = get_object_or_404(LiveSession, id=session_id)
        
        # Check permissions
        if session.channel.owner != request.user and session.director != request.user:
            return Response({
                'success': False,
                'message': 'Only director can end the stream'
            }, status=status.HTTP_403_FORBIDDEN)
        
        session.is_active = False
        session.save(update_fields=['is_active'])
        
        return Response({
            'success': True,
            'message': 'Live session ended successfully.'
        })


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def get_livekit_token(request, session_id):
    """Generate LiveKit token for current user with role-based permissions"""
    session = get_object_or_404(LiveSession, id=session_id)
    participant_identity = str(request.user.id)
    participant_name = request.user.username

    grant = api.VideoGrants()
    grant.room_join = True
    grant.room = session.livekit_room_name

    # Role determination
    is_director = (session.channel.owner == request.user) or (session.director == request.user)
    is_camera_operator = request.user in session.camera_operators.all()
    
    if is_director:
        role = 'director'
        grant.can_publish = True
        grant.can_subscribe = True
        grant.can_publish_data = True
        grant.room_admin = True
    elif is_camera_operator or session.host == request.user:
        role = 'camera'
        grant.can_publish = True
        grant.can_subscribe = False
        grant.can_publish_data = True
    else:
        role = 'viewer'
        grant.can_publish = False
        grant.can_subscribe = True

    token = api.AccessToken(
        settings.LIVEKIT_API_KEY,
        settings.LIVEKIT_API_SECRET,
    ).with_identity(participant_identity).with_name(participant_name).with_grants(grant).with_ttl(timedelta(hours=2))

    return Response({
        'success': True,
        'data': {
            'token': token.to_jwt(),
            'url': settings.LIVEKIT_URL,
            'role': role
        }
    })


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def update_active_feed(request, session_id):
    """Director updates the main active feed with proper async handling and validation"""
    session = get_object_or_404(LiveSession, id=session_id)
    
    # Check if user is director
    is_director = (session.director == request.user)
    if session.channel:
        is_director = is_director or (session.channel.owner == request.user)
    
    if not is_director:
        return Response({
            'success': False,
            'message': 'Only director can switch feeds'
        }, status=status.HTTP_403_FORBIDDEN)
    
    active_camera_id = request.data.get('active_camera')
    if not active_camera_id:
        return Response({
            'success': False,
            'message': 'No camera ID provided'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    # Validate camera ID
    valid_camera_ids = set()
    valid_camera_ids.add(str(session.host_id))
    for op_id in session.camera_operators.values_list('id', flat=True):
        valid_camera_ids.add(str(op_id))
    
    if str(active_camera_id) not in valid_camera_ids:
        return Response({
            'success': False,
            'message': 'Invalid camera ID. Must be host or a registered camera operator.',
            'valid_ids': list(valid_camera_ids)
        }, status=status.HTTP_400_BAD_REQUEST)
    
    metadata = json.dumps({"active_camera": active_camera_id})
    lkapi = None
    
    try:
        # Run LiveKit update in async context with proper error handling
        async def livekit_update():
            nonlocal lkapi
            lkapi = api.LiveKitAPI(
                settings.LIVEKIT_URL.replace('wss://', 'https://'),
                settings.LIVEKIT_API_KEY,
                settings.LIVEKIT_API_SECRET
            )
            
            update_req = UpdateRoomMetadataRequest(
                room=session.livekit_room_name,
                metadata=metadata
            )
            await lkapi.room.update_room_metadata(update_req)
        
        asyncio.run(livekit_update())
        
        # Save DB update
        session.active_camera = active_camera_id
        session.save(update_fields=['active_camera'])
        
        return Response({
            'success': True,
            'message': 'Active feed updated successfully.',
            'active_camera': active_camera_id
        })
    except Exception as e:
        return Response({
            'success': False,
            'message': f'LiveKit error: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    finally:
        # Ensure LiveKit client is always closed
        if lkapi:
            try:
                asyncio.run(lkapi.aclose())
            except Exception:
                pass


class ChannelCameraOperatorAPIView(generics.GenericAPIView):
    """Add or remove camera operators from a channel"""
    permission_classes = (permissions.IsAuthenticated,)
    
    def post(self, request, channel_id):
        """Add camera operator"""
        channel = get_object_or_404(Channel, id=channel_id)
        
        if channel.owner != request.user:
            return Response({
                'success': False,
                'message': 'Only channel owner can manage camera operators'
            }, status=status.HTTP_403_FORBIDDEN)
        
        username = request.data.get('username')
        if not username:
            return Response({
                'success': False,
                'message': 'Username required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            user = User.objects.get(username=username)
            if user == request.user:
                return Response({
                    'success': False,
                    'message': 'You cannot add yourself as a camera operator'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            channel.camera_operators.add(user)
            return Response({
                'success': True,
                'message': f'{user.username} added as camera operator'
            })
        except User.DoesNotExist:
            return Response({
                'success': False,
                'message': 'User not found'
            }, status=status.HTTP_404_NOT_FOUND)
    
    def delete(self, request, channel_id):
        """Remove camera operator"""
        channel = get_object_or_404(Channel, id=channel_id)
        
        if channel.owner != request.user:
            return Response({
                'success': False,
                'message': 'Only channel owner can manage camera operators'
            }, status=status.HTTP_403_FORBIDDEN)
        
        username = request.data.get('username')
        if not username:
            return Response({
                'success': False,
                'message': 'Username required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            user = User.objects.get(username=username)
            channel.camera_operators.remove(user)
            return Response({
                'success': True,
                'message': f'{user.username} removed from camera operators'
            })
        except User.DoesNotExist:
            return Response({
                'success': False,
                'message': 'User not found'
            }, status=status.HTTP_404_NOT_FOUND)


class SearchUsersForCameraAPIView(generics.GenericAPIView):
    """Search users to add as camera operators"""
    permission_classes = (permissions.IsAuthenticated,)
    
    def get(self, request, channel_id):
        channel = get_object_or_404(Channel, id=channel_id)
        
        if channel.owner != request.user:
            return Response({
                'success': False,
                'message': 'Only channel owner can search for camera operators'
            }, status=status.HTTP_403_FORBIDDEN)
        
        query = request.query_params.get('q', '').strip()
        if not query:
            return Response({
                'success': True,
                'data': {'users': []}
            })
        
        users = User.objects.filter(
            Q(username__icontains=query) |
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query) |
            Q(email__icontains=query)
        ).exclude(id=request.user.id)[:10]
        
        from accounts.serializers import UserSerializer
        serializer = UserSerializer(users, many=True)
        
        return Response({
            'success': True,
            'data': {'users': serializer.data}
        })