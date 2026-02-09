import uuid
from django.db import models
from django.contrib.auth.models import User
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType

class Notification(models.Model):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True)
    TYPES = [
        ('mention', 'Mentioned you'),
        ('like', 'Liked your post'),
        ('comment', 'Commented on your post'),
        ('reply', 'Replied to your comment'),
        ('collab', 'Requested collaboration'),
        ('follow', 'Started following you'),
        ('live', 'Went live'),
        ('answer', 'Answered your question'),
        ('solved', 'Marked your answer as correct'),
        ('camera_request', 'Requested to go live'),
    ]

    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_notifications')
    notification_type = models.CharField(max_length=20, choices=TYPES, db_index=True)
    
    # Generic Relation to the target object (e.g., the Post, Comment, or Link)
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE, null=True, blank=True)
    object_id = models.PositiveIntegerField(null=True, blank=True)
    content_object = GenericForeignKey('content_type', 'object_id')
    
    is_read = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            # Primary query: user's unread notifications
            models.Index(fields=['recipient', 'is_read', '-created_at']),
            # Count unread notifications
            models.Index(fields=['recipient', 'is_read']),
        ]

    def __str__(self):
        return f"{self.sender} {self.notification_type} -> {self.recipient}"