from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.db.models import Q, Count
from livekit import api
import json
import asyncio

from .models import Channel, LiveSession, User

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
def create_live_session_view(request, channel_id):
    """
    Create a new live session for a channel.
    Only channel owner can create sessions.
    """
    channel = get_object_or_404(Channel, id=channel_id)
    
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
    is_director = (session.director == request.user) or (session.channel.owner == request.user)
    is_camera_operator = request.user in session.camera_operators.all()
    is_host = session.host == request.user
    is_following = session.channel.is_followed_by(request.user)
    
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
    if session.channel.owner != request.user and session.director != request.user:
        return JsonResponse({'error': 'Only director can end the stream'}, status=403)
    
    session.is_active = False
    session.save(update_fields=['is_active'])
    
    return JsonResponse({'status': 'ended', 'redirect_url': '/feed/live/channels/'})


# -------------------------------
# LiveKit Token API
# -------------------------------

@login_required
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
    ).with_identity(participant_identity).with_name(participant_name).with_grants(grant)

    return JsonResponse({
        'token': token.to_jwt(),
        'url': settings.LIVEKIT_URL,
        'role': role
    })


# -------------------------------
# Director-Controlled Camera Switching
# -------------------------------

from livekit.api import UpdateRoomMetadataRequest

@login_required
@csrf_exempt
def update_active_feed(request, session_id):
    """
    Director updates the main active feed (synchronous version).
    """
    if request.method != 'POST':
        return JsonResponse({'error': 'Invalid method'}, status=405)

    session = get_object_or_404(LiveSession, id=session_id)

    # Check if user is director (channel owner or session director)
    is_director = (session.channel.owner == request.user) or (session.director == request.user)
    if not is_director:
        return JsonResponse({'error': 'Only director can switch feeds'}, status=403)

    active_camera_id = request.POST.get('active_camera')
    if not active_camera_id:
        return JsonResponse({'error': 'No camera ID provided'}, status=400)

    metadata = json.dumps({"active_camera": active_camera_id})

    try:
        # Run LiveKit update safely
        async def livekit_update():
            lkapi = api.LiveKitAPI(
                settings.LIVEKIT_URL.replace('wss://', 'https://'),
                settings.LIVEKIT_API_KEY,
                settings.LIVEKIT_API_SECRET
            )

            # Correct usage with UpdateRoomMetadataRequest
            update_req = UpdateRoomMetadataRequest(
                room=session.livekit_room_name,
                metadata=metadata
            )
            await lkapi.room.update_room_metadata(update_req)
            await lkapi.aclose()

        asyncio.run(livekit_update())

        # Save DB synchronously
        session.active_camera = active_camera_id
        session.save(update_fields=['active_camera'])

        return JsonResponse({'status': 'switched'})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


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
    is_director = (session.channel.owner == request.user) or (session.director == request.user)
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
    is_director = (session.channel.owner == request.user) or (session.director == request.user)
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
def request_camera_switch(request, session_id):
    """
    Allow a camera operator to request the director to switch feed.
    Could be extended for notifications or queueing system.
    """
    session = get_object_or_404(LiveSession, id=session_id)

    if request.user not in session.camera_operators.all():
        return JsonResponse({'error': 'Only camera operators can request feed switch'}, status=403)

    return JsonResponse({'status': 'requested'})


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
