from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from .models import Notification
from .services import NotificationService

@login_required
def get_notifications(request):
    """API to fetch unread count and recent notifications."""
    unread_count = Notification.objects.filter(recipient=request.user, is_read=False).count()
    recent = Notification.objects.filter(recipient=request.user).select_related('sender__profile')[:10]
    
    data = []
    for n in recent:
        sender = n.sender
        sender_avatar = sender.profile.profile_picture.url if hasattr(sender, 'profile') and sender.profile.profile_picture else '/static/images/default-avatar.png'
        
        # Resolve text and url
        text = n.get_notification_type_display() # Use the full display text e.g. "Mentioned you"
        url = NotificationService.get_target_url(n.content_object, n.notification_type)
        
        data.append({
            'uuid': n.uuid,
            'sender': sender.username,
            'sender_avatar': sender_avatar,
            'text': text,
            'url': url,
            'timestamp': n.created_at.strftime('%b %d, %H:%M'),
            'is_read': n.is_read
        })
        
    return JsonResponse({
        'unread_count': unread_count,
        'notifications': data
    })

from django.shortcuts import render, redirect

@login_required
def all_notifications_view(request):
    """Full page view for notifications history."""
    filter_type = request.GET.get('filter', 'all')
    
    notifications = Notification.objects.filter(recipient=request.user)
    
    if filter_type == 'unread':
        notifications = notifications.filter(is_read=False)
    
    # Optimize query
    notifications = notifications.select_related('sender__profile', 'content_type').order_by('-created_at')[:50]
    
    # Process URLs for template
    notif_list = []
    for n in notifications:
        n.target_url = NotificationService.get_target_url(n.content_object, n.notification_type)
        notif_list.append(n)

    return render(request, 'notifications/all_notifications.html', {
        'notifications': notif_list,
        'active_filter': filter_type
    })

@login_required
def mark_all_read(request):
    Notification.objects.filter(recipient=request.user, is_read=False).update(is_read=True)
    return redirect('all_notifications')

@login_required
def mark_read(request, notif_uuid):
    if request.method == 'POST':
        Notification.objects.filter(uuid=notif_uuid, recipient=request.user).update(is_read=True)
        return JsonResponse({'status': 'ok'})
    return JsonResponse({'status': 'error'})