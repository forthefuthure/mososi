import uuid
from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from django.db.models.signals import m2m_changed
from django.dispatch import receiver


class Channel(models.Model):
    """
    Channel model representing a live streaming channel.
    Each channel can have multiple live sessions over time.
    """
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True)
    name = models.CharField(max_length=255)
    unique_number = models.IntegerField(unique=True, editable=False)
    description = models.TextField(blank=True, null=True)
    owner = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='owned_channels'
    )
    followers = models.ManyToManyField(
        User, related_name='followed_channels', blank=True
    )
    camera_operators = models.ManyToManyField(
        User, related_name='camera_channels', blank=True,
        help_text="Users who can broadcast as camera operators in this channel's live sessions"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Channel #{self.unique_number}: {self.name}"

    def save(self, *args, **kwargs):
        if not self.unique_number:
            # Generate unique number if not set
            last_channel = Channel.objects.order_by('-unique_number').first()
            self.unique_number = (last_channel.unique_number + 1) if last_channel else 1000
        super().save(*args, **kwargs)

    def get_active_session(self):
        """Get the currently active live session for this channel."""
        return self.live_sessions.filter(is_active=True).first()

    def is_followed_by(self, user):
        """Check if a user follows this channel."""
        return self.followers.filter(id=user.id).exists()
    
    def is_camera_operator(self, user):
        """Check if a user is a camera operator for this channel."""
        return self.camera_operators.filter(id=user.id).exists() or self.owner == user


class LiveSession(models.Model):
    """
    Live session model representing an active live stream.
    Each session belongs to a Channel.
    """
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True)
    channel = models.ForeignKey(
        Channel, on_delete=models.CASCADE, related_name='live_sessions', null=True, blank=True
    )
    host = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='hosted_lives'
    )
    title = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True)

    collaborators = models.ManyToManyField(User, related_name='collaborating_lives', blank=True)
    camera_count = models.IntegerField(default=1)
    active_camera = models.CharField(max_length=100, default='', blank=True)

    director = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True,
                                 related_name="directed_sessions")
    camera_operators = models.ManyToManyField(User, related_name="camera_sessions", blank=True)
    livekit_room_name = models.CharField(max_length=100, unique=True, null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        # Set fields independent of Many-to-Many relationships
        if not self.livekit_room_name:
            self.livekit_room_name = f"session_{uuid.uuid4().hex[:8]}"
        if not self.director:
            self.director = self.host
        
        # Set default active_camera to host ID (will be updated via signal when operators are added)
        if not self.active_camera and self.host_id:
            self.active_camera = str(self.host_id)
        
        super().save(*args, **kwargs)

    def __str__(self):
        return f"LIVE: {self.title} by {self.host.username}"

    # --- Helper Methods ---
    def get_all_camera_users(self):
        return User.objects.filter(
            models.Q(id=self.host.id) | models.Q(id__in=self.camera_operators.values_list('id', flat=True))
        )

    def switch_active_camera(self, user_identity: str):
        valid_ids = [str(u.id) for u in self.get_all_camera_users()]
        if user_identity in valid_ids:
            self.active_camera = user_identity
            super().save(update_fields=['active_camera'])
            return True
        return False

    def add_camera_operator(self, user: User):
        if user not in self.camera_operators.all():
            self.camera_operators.add(user)

    def remove_camera_operator(self, user: User):
        if user in self.camera_operators.all():
            self.camera_operators.remove(user)


class LiveComment(models.Model):
    session = models.ForeignKey(
        LiveSession, on_delete=models.CASCADE, related_name='live_comments'
    )
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"{self.author.username} on {self.session.title}: {self.text[:20]}..."


# Signal handlers for LiveSession camera_operators ManyToMany relationship
@receiver(m2m_changed, sender=LiveSession.camera_operators.through)
def update_active_camera_on_operator_change(sender, instance, action, pk_set, **kwargs):
    """
    Update active_camera when camera operators are added.
    Only updates if active_camera is empty or was set to host.
    """
    if action == 'post_add' and pk_set:
        # If no active camera set, or it's set to host, use the first added operator
        if not instance.active_camera or instance.active_camera == str(instance.host_id):
            first_operator_id = list(pk_set)[0]
            instance.active_camera = str(first_operator_id)
            instance.save(update_fields=['active_camera'])
