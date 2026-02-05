"""
Caching Services
Centralized caching for expensive/frequent queries.
"""

from django.core.cache import cache
from django.conf import settings
import logging

logger = logging.getLogger(__name__)

# Cache timeout constants (in seconds)
CACHE_SHORT = 60  # 1 minute
CACHE_MEDIUM = 300  # 5 minutes
CACHE_LONG = 3600  # 1 hour


def get_trending_tags(limit: int = 10) -> list:
    """
    Get trending hashtags with caching.
    
    Args:
        limit: Number of tags to return
        
    Returns:
        List of Tag objects
    """
    cache_key = f'trending_tags_{limit}'
    tags = cache.get(cache_key)
    
    if tags is None:
        from interactions.models import Tag
        tags = list(Tag.objects.order_by('-usage_count')[:limit])
        cache.set(cache_key, tags, CACHE_MEDIUM)
        logger.debug(f"Cache MISS: {cache_key}")
    else:
        logger.debug(f"Cache HIT: {cache_key}")
    
    return tags


def get_unread_notification_count(user) -> int:
    """
    Get unread notification count with caching.
    Invalidated when new notification is created.
    
    Args:
        user: User object
        
    Returns:
        int: Unread count
    """
    cache_key = f'unread_notif_count_{user.id}'
    count = cache.get(cache_key)
    
    if count is None:
        from notifications.models import Notification
        count = Notification.objects.filter(recipient=user, is_read=False).count()
        cache.set(cache_key, count, CACHE_SHORT)
    
    return count


def invalidate_notification_count(user_id: int):
    """Invalidate notification count cache when new notification arrives."""
    cache_key = f'unread_notif_count_{user_id}'
    cache.delete(cache_key)


def get_unread_message_count(user) -> int:
    """
    Get unread message count with caching.
    
    Args:
        user: User object
        
    Returns:
        int: Unread message count
    """
    cache_key = f'unread_msg_count_{user.id}'
    count = cache.get(cache_key)
    
    if count is None:
        from chat.models import ChatMessage
        count = ChatMessage.objects.filter(
            receiver=user, 
            is_read=False, 
            is_hidden_receiver=False
        ).count()
        cache.set(cache_key, count, CACHE_SHORT)
    
    return count


def invalidate_message_count(user_id: int):
    """Invalidate message count cache when new message arrives."""
    cache_key = f'unread_msg_count_{user_id}'
    cache.delete(cache_key)


def get_pending_friend_requests_count(user) -> int:
    """
    Get pending friend request count with caching.
    
    Args:
        user: User object
        
    Returns:
        int: Pending request count
    """
    cache_key = f'pending_friend_count_{user.id}'
    count = cache.get(cache_key)
    
    if count is None:
        from connection.models import Link
        count = Link.objects.filter(receiver=user, status='pending').count()
        cache.set(cache_key, count, CACHE_SHORT)
    
    return count


def invalidate_friend_request_count(user_id: int):
    """Invalidate friend request count cache."""
    cache_key = f'pending_friend_count_{user_id}'
    cache.delete(cache_key)


def get_user_connection_ids(user) -> set:
    """
    Get set of user IDs that the user is connected with.
    Useful for filtering suggestions.
    
    Args:
        user: User object
        
    Returns:
        set: Set of connected user IDs
    """
    cache_key = f'user_connections_{user.id}'
    connection_ids = cache.get(cache_key)
    
    if connection_ids is None:
        from connection.models import Link
        from django.db.models import Q
        
        links = Link.objects.filter(
            Q(sender=user) | Q(receiver=user),
            status='accepted'
        ).values_list('sender_id', 'receiver_id')
        
        connection_ids = set()
        for sender_id, receiver_id in links:
            if sender_id != user.id:
                connection_ids.add(sender_id)
            if receiver_id != user.id:
                connection_ids.add(receiver_id)
        
        cache.set(cache_key, connection_ids, CACHE_MEDIUM)
    
    return connection_ids


def invalidate_user_connections(user_id: int):
    """Invalidate user connections cache."""
    cache_key = f'user_connections_{user_id}'
    cache.delete(cache_key)


# Context processor to add cached counts to templates
def cached_counts(request):
    """
    Template context processor that adds cached notification/message counts.
    Add to TEMPLATES['OPTIONS']['context_processors'] in settings.py.
    """
    if not request.user.is_authenticated:
        return {}
    
    return {
        'total_unread': get_unread_notification_count(request.user),
        'unread_messages': get_unread_message_count(request.user),
        'pending_count': get_pending_friend_requests_count(request.user),
    }
