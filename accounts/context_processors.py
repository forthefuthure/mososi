from .models import CreatorInfo

def creator_info_context(request):
    return {'creator_info': CreatorInfo.objects.all()}


# accounts/context_processors.py
from connection.models import Link, Message
from django.db.models import Q

def header_context(request):
    total_unread = 0
    if request.user.is_authenticated:
        linked = Link.objects.filter(
            (Q(sender=request.user) | Q(receiver=request.user)),
            status='accepted'
        )
        linked_users = [
            link.receiver if link.sender == request.user else link.sender
            for link in linked
        ]
        for user in linked_users:
            total_unread += Message.objects.filter(sender=user, receiver=request.user, is_read=False).count()
    return {'total_unread': total_unread}
