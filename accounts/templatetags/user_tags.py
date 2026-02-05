"""
User Template Tags
Reusable template components for user display.
"""

from django import template
from django.contrib.auth.models import User

register = template.Library()


@register.inclusion_tag('includes/user_avatar.html')
def user_avatar(user, size=48, show_online=False):
    """
    Render a user avatar with consistent fallback and optional online indicator.
    
    Usage:
        {% load user_tags %}
        {% user_avatar user size=64 %}
        {% user_avatar user size=48 show_online=True %}
    """
    return {
        'user': user,
        'size': size,
        'show_online': show_online,
    }


@register.inclusion_tag('includes/user_card.html')
def user_card(user, current_user=None, show_actions=True):
    """
    Render a user card with avatar, name, and action buttons.
    
    Usage:
        {% load user_tags %}
        {% user_card user request.user %}
    """
    from connection.models import Link
    from django.db.models import Q
    
    # Determine link status if current_user provided
    link_status = None
    link_is_sender = False
    
    if current_user and current_user != user and current_user.is_authenticated:
        try:
            link = Link.objects.filter(
                Q(sender=current_user, receiver=user) | Q(sender=user, receiver=current_user)
            ).first()
            if link:
                link_status = link.status
                link_is_sender = (link.sender == current_user)
        except:
            pass
    
    return {
        'user': user,
        'current_user': current_user,
        'link_status': link_status,
        'link_is_sender': link_is_sender,
        'show_actions': show_actions,
    }


@register.inclusion_tag('includes/user_list.html')
def user_list(users, current_user=None, show_actions=True, empty_message="No users found."):
    """
    Render a list of users.
    
    Usage:
        {% load user_tags %}
        {% user_list users request.user show_actions=True %}
    """
    return {
        'users': users,
        'current_user': current_user,
        'show_actions': show_actions,
        'empty_message': empty_message,
    }


@register.simple_tag
def get_user_avatar_url(user, default_url='/static/images/default-avatar.png'):
    """
    Get user's avatar URL with fallback.
    
    Usage:
        {% load user_tags %}
        <img src="{% get_user_avatar_url user %}" alt="Avatar">
    """
    if not user:
        return default_url
    
    try:
        if hasattr(user, 'profile') and user.profile:
            return user.profile.get_profile_picture_url()
    except:
        pass
    
    return default_url


@register.filter
def mutual_friends_count(user, target_user):
    """
    Filter to get mutual friends count between two users.
    
    Usage:
        {{ user|mutual_friends_count:target_user }}
    """
    if not user or not target_user or user == target_user:
        return 0
    
    from connection.models import Link
    from django.db.models import Q
    
    # Get user's friends
    user_friends = set(
        Link.objects.filter(
            Q(sender=user, status='accepted') | Q(receiver=user, status='accepted')
        ).values_list('sender_id', 'receiver_id').distinct()
    )
    
    # Get target's friends
    target_friends = set(
        Link.objects.filter(
            Q(sender=target_user, status='accepted') | Q(receiver=target_user, status='accepted')
        ).values_list('sender_id', 'receiver_id').distinct()
    )
    
    # Calculate intersection (mutuals)
    user_ids = set()
    target_ids = set()
    
    for s1, r1 in user_friends:
        user_ids.add(s1 if s1 != user.id else r1)
    for s2, r2 in target_friends:
        target_ids.add(s2 if s2 != target_user.id else r2)
    
    return len(user_ids & target_ids)
