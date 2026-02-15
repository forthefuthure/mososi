"""
Feature Phone Views
Simplified views for low-end devices and feature phones
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q, Count
from django.contrib.auth.models import User

# Import models from other apps
from normal_feed.models import NormalPost, Comment
from chat.models import ChatMessage, MessageRequest
from accounts.models import Profile

# Constants for pagination
POSTS_PER_PAGE = 3
CHATS_PER_PAGE = 5
MESSAGES_PER_PAGE = 4
AUTO_REFRESH_SECONDS = 60


def login_view(request):
    """Simplified login for feature phones."""
    if request.user.is_authenticated:
        return redirect('feature:feed')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        
        if user:
            login(request, user)
            next_url = request.POST.get('next', 'feature:feed')
            return redirect(next_url)
        else:
            messages.error(request, 'Invalid username or password. Please try again.')
    
    return render(request, 'feature/auth/login.html', {
        'next': request.GET.get('next', ''),
    })


def logout_view(request):
    """Simple logout."""
    logout(request)
    return redirect('feature:login')


@login_required
def feed_view(request, page=1):
    """Text-only feed with pagination (3 items per page)."""
    posts = NormalPost.objects.filter(
        visibility='public'
    ).select_related('author').annotate(
        comment_count=Count('comments'),
        like_count=Count('likes')
    ).order_by('-created_at')
    
    paginator = Paginator(posts, POSTS_PER_PAGE)
    page_obj = paginator.get_page(page)
    
    # Count unread messages for badge
    unread_messages = ChatMessage.objects.filter(
        receiver=request.user,
        is_read=False
    ).count()
    
    return render(request, 'feature/feed/feed.html', {
        'posts': page_obj,
        'page': page,
        'has_next': page_obj.has_next(),
        'has_previous': page_obj.has_previous(),
        'unread_messages': unread_messages,
        'auto_refresh': request.session.get('auto_refresh', True),
        'refresh_interval': AUTO_REFRESH_SECONDS,
    })


@login_required
def post_detail_view(request, post_uuid):
    """Simplified post detail."""
    post = get_object_or_404(
        NormalPost.objects.select_related('author').annotate(
            comment_count=Count('comments'),
            like_count=Count('likes')
        ),
        uuid=post_uuid
    )
    
    comments = post.comments.filter(parent=None).select_related('author')[:10]
    
    return render(request, 'feature/feed/post_detail.html', {
        'post': post,
        'comments': comments,
    })


@login_required
def create_post_view(request):
    """Create text-only post."""
    if request.method == 'POST':
        content = request.POST.get('content', '').strip()
        
        if content:
            NormalPost.objects.create(
                author=request.user,
                content=content,
                visibility='public'
            )
            messages.success(request, 'Your post has been created!')
            return redirect('feature:feed')
        else:
            messages.error(request, 'Please write something before posting.')
    
    return render(request, 'feature/feed/create_post.html')


@login_required
def chat_list_view(request):
    """List of recent conversations."""
    # Get all users the current user has chatted with
    sent_to = ChatMessage.objects.filter(
        sender=request.user
    ).values('receiver').distinct()
    
    received_from = ChatMessage.objects.filter(
        receiver=request.user
    ).values('sender').distinct()
    
    chat_users = User.objects.filter(
        Q(id__in=sent_to) | Q(id__in=received_from)
    ).exclude(id=request.user.id)
    
    # Get last message and unread count for each
    chats = []
    for user in chat_users[:CHATS_PER_PAGE]:
        last_message = ChatMessage.objects.filter(
            Q(sender=request.user, receiver=user) |
            Q(sender=user, receiver=request.user)
        ).order_by('-created_at').first()
        
        unread = ChatMessage.objects.filter(
            sender=user,
            receiver=request.user,
            is_read=False
        ).count()
        
        chats.append({
            'user': user,
            'last_message': last_message,
            'unread': unread,
        })
    
    # Sort by most recent message
    chats.sort(key=lambda x: x['last_message'].created_at if x['last_message'] else x['user'].date_joined, reverse=True)
    
    return render(request, 'feature/chat/chat_list.html', {
        'chats': chats,
    })


@login_required
def chat_room_view(request, username):
    """Chat room with specific user."""
    chat_user = get_object_or_404(User, username=username)
    
    # Mark messages as read
    ChatMessage.objects.filter(
        sender=chat_user,
        receiver=request.user,
        is_read=False
    ).update(is_read=True)
    
    # Get recent messages
    messages_qs = ChatMessage.objects.filter(
        Q(sender=request.user, receiver=chat_user) |
        Q(sender=chat_user, receiver=request.user)
    ).order_by('-created_at')[:MESSAGES_PER_PAGE]
    
    messages_list = list(reversed(messages_qs))
    
    return render(request, 'feature/chat/chat_room.html', {
        'chat_user': chat_user,
        'messages': messages_list,
        'auto_refresh': request.session.get('auto_refresh', True),
        'refresh_interval': AUTO_REFRESH_SECONDS,
    })


@login_required
def send_message_view(request, username):
    """Send a message (POST only)."""
    if request.method == 'POST':
        chat_user = get_object_or_404(User, username=username)
        content = request.POST.get('message', '').strip()
        
        if content:
            ChatMessage.objects.create(
                sender=request.user,
                receiver=chat_user,
                content=content
            )
    
    return redirect('feature:chat_room', username=username)


@login_required
def my_profile_view(request):
    """View own profile."""
    return profile_view(request, request.user.username)


@login_required
def profile_view(request, username):
    """View any user profile."""
    user = get_object_or_404(User, username=username)
    
    # Get user's posts
    posts = NormalPost.objects.filter(
        author=user,
        visibility='public'
    ).order_by('-created_at')[:5]
    
    # Get follower counts
    followers_count = user.followers.count() if hasattr(user, 'followers') else 0
    following_count = user.following.count() if hasattr(user, 'following') else 0
    
    return render(request, 'feature/profile/profile.html', {
        'profile_user': user,
        'posts': posts,
        'followers_count': followers_count,
        'following_count': following_count,
        'is_own_profile': user == request.user,
    })


@login_required
def toggle_refresh_view(request):
    """Toggle auto-refresh on/off."""
    current = request.session.get('auto_refresh', True)
    request.session['auto_refresh'] = not current
    
    status = 'ON' if not current else 'OFF'
    messages.success(request, f'Auto-refresh is now {status}')
    
    return redirect(request.META.get('HTTP_REFERER', 'feature:feed'))
