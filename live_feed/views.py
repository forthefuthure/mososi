from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.db.models import Q, Count
from django.db import transaction
from asgiref.sync import sync_to_async
from livekit import api
from livekit.api import UpdateRoomMetadataRequest
import json
import asyncio
from datetime import timedelta

from .models import Channel, LiveSession, User
from functools import wraps
from django.core.cache import cache


def rate_limited(max_calls=10, period=60):
    """
    Rate limiting decorator for views.
    
    Args:
        max_calls: Maximum number of calls allowed in the period
        period: Time period in seconds
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if request.user.is_authenticated:
                key = f"rate_limit:{request.user.id}:{view_func.__name__}"
                current = cache.get(key, 0)
                
                if current >= max_calls:
                    return JsonResponse({
                        'error': f'Rate limit exceeded. Try again in {period} seconds.'
                    }, status=429)
                
                cache.set(key, current + 1, period)
            
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


# -------------------------------
# Channel Views
# -------------------------------

@login_required
def channel_list_view(request):
    """
    Display all channels with follow/unfollow functionality.
    Shows channels the user owns, follows, and all public channels.
    """
    from django.db.models import Prefetch
    
    # Prefetch active sessions to avoid N+1 queries
    active_sessions_prefetch = Prefetch(
        'live_sessions',
        queryset=LiveSession.objects.filter(is_active=True).select_related('host', 'host__profile'),
        to_attr='active_sessions_list'
    )
    
    user_channels = Channel.objects.filter(owner=request.user).prefetch_related(active_sessions_prefetch)
    followed_channels = Channel.objects.filter(followers=request.user).exclude(owner=request.user).prefetch_related(active_sessions_prefetch)
    other_channels = Channel.objects.exclude(
        Q(owner=request.user) | Q(followers=request.user)
    ).prefetch_related(active_sessions_prefetch).annotate(
        follower_count=Count('followers'),
        active_session_count=Count('live_sessions', filter=Q(live_sessions__is_active=True))
    ).order_by('-follower_count', '-created_at')
    
    # Get live channels for sidebar
    live_channels = Channel.objects.filter(
        live_sessions__is_active=True
    ).distinct().prefetch_related(active_sessions_prefetch)[:4]
    
    # Get trending channels (most followers)
    trending_channels = Channel.objects.annotate(
        follower_count=Count('followers')
    ).order_by('-follower_count')[:10]
    
    # Get platform stats
    total_channels = Channel.objects.count()
    total_viewers = LiveSession.objects.filter(is_active=True).count() * 5  # Estimate
    
    return render(request, 'live_feed/channel_list.html', {
        'user_channels': user_channels,
        'followed_channels': followed_channels,
        'other_channels': other_channels,
        'live_channels': live_channels,
        'trending_channels': trending_channels,
        'total_channels': total_channels,
        'total_viewers': total_viewers,
    })


@login_required
def channel_dashboard_view(request, channel_id):
    """
    Dashboard for channel owner/director.
    Shows current live session, camera operators, viewer count, and controls.
    """
    channel = get_object_or_404(Channel, id=channel_id)
    
    # Check if user is owner
    if channel.owner != request.user:
        messages.error(request, "You don't have permission to access this dashboard.")
        return redirect('live_feed:channel_list')
    
    active_session = channel.get_active_session()
    
    # Get camera operators with profile info
    camera_operators = channel.camera_operators.select_related('profile').all()
    
    return render(request, 'live_feed/channel_dashboard.html', {
        'channel': channel,
        'active_session': active_session,
        'camera_operators': camera_operators,
    })


@login_required
@require_http_methods(["POST"])
def follow_channel_view(request, channel_id):
    """
    Follow a channel (AJAX endpoint).
    """
    channel = get_object_or_404(Channel, id=channel_id)
    
    if channel.is_followed_by(request.user):
        channel.followers.remove(request.user)
        followed = False
    else:
        channel.followers.add(request.user)
        followed = True
    
    return JsonResponse({
        'status': 'success',
        'followed': followed,
        'follower_count': channel.followers.count()
    })


@login_required
def create_channel_view(request):
    """
    Create a new channel.
    """
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        description = request.POST.get('description', '').strip()
        
        if not name:
            messages.error(request, "Channel name is required.")
            return redirect('live_feed:channel_list')
        
        channel = Channel.objects.create(
            name=name,
            description=description,
            owner=request.user
        )
        
        messages.success(request, f"Channel '{channel.name}' created successfully!")
        return redirect('live_feed:channel_dashboard', channel_id=channel.id)
    
    return redirect('live_feed:channel_list')


# -------------------------------
# Live Session Views
# -------------------------------

@login_required
def live_feed_view(request):
    """
    Display all active live sessions grouped by channels.
    """
    from django.db.models import Prefetch
    
    # Get channels with active sessions
    active_sessions = LiveSession.objects.filter(is_active=True).select_related('channel', 'host', 'host__profile')
    
    # Get unique channels from active sessions
    channel_ids = active_sessions.values_list('channel_id', flat=True).distinct()
    channels = Channel.objects.filter(id__in=channel_ids).prefetch_related(
        Prefetch('live_sessions', queryset=active_sessions, to_attr='active_sessions_list')
    ).annotate(
        follower_count=Count('followers')
    )
    
    return render(request, 'live_feed/feed.html', {
        'channels': channels
    })


@login_required
@transaction.atomic
def create_live_session_view(request, channel_id):
    """
    Create a new live session for a channel.
    Only channel owner can create sessions.
    Uses atomic transaction to prevent race conditions.
    """
    channel = get_object_or_404(Channel.objects.select_for_update(), id=channel_id)
    
    # Check if user is channel owner
    if channel.owner != request.user:
        messages.error(request, "Only the channel owner can start a live session.")
        return redirect('live_feed:channel_list')
    
    # Check if there's already an active session
    active_session = channel.get_active_session()
    if active_session:
        messages.info(request, "A live session is already active for this channel.")
        return redirect('live_feed:join_session', session_id=active_session.id)
    
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        if not title:
            messages.warning(request, "Please provide a title for your stream.")
            return redirect('live_feed:channel_dashboard', channel_id=channel.id)

        # Create session
        session = LiveSession.objects.create(
            channel=channel,
            host=request.user,
            title=title,
            is_active=True,
            director=request.user
        )

        # Add host as camera operator
        session.camera_operators.add(request.user)
        
        # Copy channel's camera operators to session
        for operator in channel.camera_operators.all():
            session.camera_operators.add(operator)

        # Ensure active_camera is set correctly
        if not session.active_camera:
            session.active_camera = str(request.user.id)
            session.save(update_fields=['active_camera'])

        messages.success(request, "Live session started!")
        return redirect('live_feed:join_session', session_id=session.id)

    return redirect('live_feed:channel_dashboard', channel_id=channel.id)


@login_required
def join_session(request, session_id):
    """
    Join a session as viewer, camera operator, or director.
    """
    session = get_object_or_404(LiveSession, id=session_id)
    
    # Determine user role
    is_director = (session.director == request.user)
    is_following = False
    if session.channel:
        is_director = is_director or (session.channel.owner == request.user)
        is_following = session.channel.is_followed_by(request.user)
    
    is_camera_operator = request.user in session.camera_operators.all()
    is_host = session.host == request.user
    
    # Get camera operator IDs for filtering (only show designated operators in grid)
    camera_operator_ids = list(session.camera_operators.values_list('id', flat=True))
    camera_operator_ids.append(session.host.id)  # Host is always a camera operator
    
    return render(request, 'live_feed/room.html', {
        'session': session,
        'channel': session.channel,
        'is_director': is_director,
        'is_camera_operator': is_camera_operator,
        'is_host': is_host,
        'is_following': is_following,
        'camera_operator_ids': camera_operator_ids,
    })


@login_required
@require_http_methods(["POST"])
def end_session_view(request, session_id):
    """
    End a live session. Only director/channel owner can end.
    """
    session = get_object_or_404(LiveSession, id=session_id)
    
    # Check permissions
    is_authorized = (session.director == request.user)
    if session.channel:
        is_authorized = is_authorized or (session.channel.owner == request.user)
    
    if not is_authorized:
        return JsonResponse({'error': 'Only director can end the stream'}, status=403)
    
    session.is_active = False
    session.save(update_fields=['is_active'])
    
    return JsonResponse({'status': 'ended', 'redirect_url': '/feed/live/channels/'})


# -------------------------------
# LiveKit Token API
# -------------------------------

@login_required
@rate_limited(max_calls=30, period=60)
def get_livekit_token(request, session_id):
    """
    Generate LiveKit token for current user with role-based permissions.
    """
    session = get_object_or_404(LiveSession, id=session_id)
    participant_identity = str(request.user.id)
    participant_name = request.user.username

    grant = api.VideoGrants()
    grant.room_join = True
    grant.room = session.livekit_room_name

    # Role determination: director (channel owner or session director), camera operator, or viewer
    is_director = (session.director == request.user)
    if session.channel:
        is_director = is_director or (session.channel.owner == request.user)
    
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

    return JsonResponse({
        'token': token.to_jwt(),
        'url': settings.LIVEKIT_URL,
        'role': role
    })


# -------------------------------
# Director-Controlled Camera Switching
# -------------------------------

@login_required
@require_http_methods(["POST"])
@rate_limited(max_calls=20, period=60)
def update_active_feed(request, session_id):
    """
    Director updates the main active feed.
    Validates that camera_id belongs to a valid camera operator.
    """
    session = get_object_or_404(LiveSession, id=session_id)

    # Check if user is director (channel owner or session director)
    is_director = False
    if session.channel:
        is_director = (session.channel.owner == request.user)
    is_director = is_director or (session.director == request.user)
    
    if not is_director:
        return JsonResponse({'error': 'Only director can switch feeds'}, status=403)

    active_camera_id = request.POST.get('active_camera')
    if not active_camera_id:
        return JsonResponse({'error': 'No camera ID provided'}, status=400)

    # Validate that the camera_id is a valid camera operator or the host
    valid_camera_ids = set()
    valid_camera_ids.add(str(session.host_id))
    for op_id in session.camera_operators.values_list('id', flat=True):
        valid_camera_ids.add(str(op_id))
    
    if active_camera_id not in valid_camera_ids:
        return JsonResponse({
            'error': 'Invalid camera ID. Must be host or a registered camera operator.',
            'valid_ids': list(valid_camera_ids)
        }, status=400)

    metadata = json.dumps({"active_camera": active_camera_id})
    lkapi = None

    try:
        # Run LiveKit update in async context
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

        # Save to database
        session.active_camera = active_camera_id
        session.save(update_fields=['active_camera'])

        return JsonResponse({'status': 'switched', 'active_camera': active_camera_id})
    except Exception as e:
        return JsonResponse({'error': f'LiveKit error: {str(e)}'}, status=500)
    finally:
        # Ensure LiveKit client is always closed
        if lkapi:
            try:
                asyncio.run(lkapi.aclose())
            except Exception:
                pass


# -------------------------------
# Camera Operator Management
# -------------------------------

@login_required
@require_http_methods(["POST"])
def add_camera_operator_view(request, session_id):
    """
    Add a camera operator to the session. Only director can do this.
    """
    session = get_object_or_404(LiveSession, id=session_id)
    
    # Check permissions
    is_director = (session.director == request.user)
    if session.channel:
        is_director = is_director or (session.channel.owner == request.user)
    
    if not is_director:
        return JsonResponse({'error': 'Only director can add camera operators'}, status=403)
    
    user_id = request.POST.get('user_id')
    if not user_id:
        return JsonResponse({'error': 'User ID required'}, status=400)
    
    try:
        user = User.objects.get(id=user_id)
        session.camera_operators.add(user)
        return JsonResponse({'status': 'added', 'username': user.username})
    except User.DoesNotExist:
        return JsonResponse({'error': 'User not found'}, status=404)


@login_required
@require_http_methods(["POST"])
def remove_camera_operator_view(request, session_id):
    """
    Remove a camera operator from the session. Only director can do this.
    """
    session = get_object_or_404(LiveSession, id=session_id)
    
    # Check permissions
    is_director = (session.director == request.user)
    if session.channel:
        is_director = is_director or (session.channel.owner == request.user)
    
    if not is_director:
        return JsonResponse({'error': 'Only director can remove camera operators'}, status=403)
    
    user_id = request.POST.get('user_id')
    if not user_id:
        return JsonResponse({'error': 'User ID required'}, status=400)
    
    try:
        user = User.objects.get(id=user_id)
        session.camera_operators.remove(user)
        return JsonResponse({'status': 'removed', 'username': user.username})
    except User.DoesNotExist:
        return JsonResponse({'error': 'User not found'}, status=404)


@login_required
@require_http_methods(["POST"])
def request_camera_switch(request, session_id):
    """
    Allow a camera operator to request the director to switch feed.
    Creates a notification and sends real-time WebSocket message to director.
    """
    session = get_object_or_404(LiveSession, id=session_id)

    if request.user not in session.camera_operators.all() and request.user != session.host:
        return JsonResponse({'error': 'Only camera operators can request feed switch'}, status=403)

    # Create notification for director
    from notifications.models import Notification
    from django.contrib.contenttypes.models import ContentType
    
    # Determine the director (session director or channel owner)
    director = session.director
    if session.channel and session.channel.owner:
        director = session.channel.owner
    
    if director and director != request.user:
        content_type = ContentType.objects.get_for_model(session)
        Notification.objects.create(
            recipient=director,
            sender=request.user,
            notification_type='camera_request',
            content_type=content_type,
            object_id=session.id,
        )
        
        # Send real-time notification via WebSocket
        from channels.layers import get_channel_layer
        from asgiref.sync import async_to_sync
        
        channel_layer = get_channel_layer()
        if channel_layer:
            async_to_sync(channel_layer.group_send)(
                f"live_session_{session_id}_director",
                {
                    'type': 'camera_request_notification',
                    'operator_id': request.user.id,
                    'operator_username': request.user.username,
                    'operator_name': request.user.get_full_name() or request.user.username,
                    'message': request.POST.get('message', ''),
                }
            )

    return JsonResponse({
        'status': 'requested',
        'message': 'Your request to go live has been sent to the director'
    })


# -------------------------------
# Channel Camera Operator Management
# -------------------------------

@login_required
def search_users_for_camera(request, channel_id):
    """
    Search users to add as camera operators for a channel.
    """
    channel = get_object_or_404(Channel, id=channel_id)
    
    # Check if user is channel owner
    if channel.owner != request.user:
        return JsonResponse({'error': 'Only channel owner can manage camera operators'}, status=403)
    
    query = request.GET.get('q', '').strip()
    if not query:
        return JsonResponse({'users': []})
    
    # Search users
    from django.db.models import Q
    users = User.objects.filter(
        Q(username__icontains=query) |
        Q(first_name__icontains=query) |
        Q(last_name__icontains=query) |
        Q(email__icontains=query)
    ).exclude(id=request.user.id)[:10]
    
    # Format response
    users_data = []
    for user in users:
        is_operator = channel.camera_operators.filter(id=user.id).exists()
        users_data.append({
            'id': user.id,
            'username': user.username,
            'full_name': user.get_full_name() or user.username,
            'profile_picture': user.profile.profile_picture.url if hasattr(user, 'profile') and user.profile.profile_picture else None,
            'is_operator': is_operator
        })
    
    return JsonResponse({'users': users_data})


@login_required
@require_http_methods(["POST"])
def add_channel_camera_operator(request, channel_id):
    """
    Add a user as a camera operator for a channel.
    """
    channel = get_object_or_404(Channel, id=channel_id)
    
    # Check if user is channel owner
    if channel.owner != request.user:
        return JsonResponse({'error': 'Only channel owner can add camera operators'}, status=403)
    
    user_id = request.POST.get('user_id')
    if not user_id:
        return JsonResponse({'error': 'User ID required'}, status=400)
    
    try:
        user = User.objects.get(id=user_id)
        if channel.camera_operators.filter(id=user.id).exists():
            return JsonResponse({'error': 'User is already a camera operator'}, status=400)
        
        channel.camera_operators.add(user)
        return JsonResponse({
            'status': 'added',
            'username': user.username,
            'full_name': user.get_full_name() or user.username,
            'profile_picture': user.profile.profile_picture.url if hasattr(user, 'profile') and user.profile.profile_picture else None
        })
    except User.DoesNotExist:
        return JsonResponse({'error': 'User not found'}, status=404)


@login_required
@require_http_methods(["POST"])
def remove_channel_camera_operator(request, channel_id):
    """
    Remove a user from camera operators for a channel.
    """
    channel = get_object_or_404(Channel, id=channel_id)
    
    # Check if user is channel owner
    if channel.owner != request.user:
        return JsonResponse({'error': 'Only channel owner can remove camera operators'}, status=403)
    
    user_id = request.POST.get('user_id')
    if not user_id:
        return JsonResponse({'error': 'User ID required'}, status=400)
    
    try:
        user = User.objects.get(id=user_id)
        if not channel.camera_operators.filter(id=user.id).exists():
            return JsonResponse({'error': 'User is not a camera operator'}, status=400)
        
        channel.camera_operators.remove(user)
        return JsonResponse({'status': 'removed', 'username': user.username})
    except User.DoesNotExist:
        return JsonResponse({'error': 'User not found'}, status=404)
