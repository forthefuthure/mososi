import uuid
from django.db import models
from django.contrib.auth.models import User
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType

class Tag(models.Model):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True)
    name = models.CharField(max_length=100, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    usage_count = models.IntegerField(default=0)

    def __str__(self):
        return f"#{self.name}"

class Mention(models.Model):
    """
    Tracks a mention of a user in any piece of content.
    """
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True)
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='mentions_created')
    receiver = models.ForeignKey(User, on_delete=models.CASCADE, related_name='mentions_received')
    
    # Generic Relation to link to Post, Comment, etc.
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveIntegerField()
    content_object = GenericForeignKey('content_type', 'object_id')
    
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    def __str__(self):
        return f"@{self.sender.username} mentioned @{self.receiver.username}"