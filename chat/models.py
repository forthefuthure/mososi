"""
Chat Models
- ChatMessage: Text messages between users
- MessageAttachment: Images, audio, documents attached to messages
- MessageReaction: Emoji reactions to messages
"""

import uuid
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


def attachment_upload_path(instance, filename):
    """Generate upload path for attachments."""
    ext = filename.split('.')[-1].lower()
    timestamp = timezone.now().strftime('%Y%m%d_%H%M%S')
    new_filename = f"{instance.message.sender.id}_{timestamp}.{ext}"
    return f"chat_attachments/{instance.attachment_type}/{new_filename}"


class ChatMessage(models.Model):
    """
    A message in a chat conversation between two users.
    """
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True)
    sender = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='sent_chat_messages'
    )
    receiver = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='received_chat_messages'
    )
    content = models.TextField(blank=True, default='')  # Can be empty if only attachment
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Status
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)
    
    # Soft delete (hide from one user without deleting for other)
    is_hidden_sender = models.BooleanField(default=False)
    is_hidden_receiver = models.BooleanField(default=False)
    is_deleted = models.BooleanField(default=False)  # Fully deleted
    
    # Reply to another message
    reply_to = models.ForeignKey(
        'self', 
        null=True, 
        blank=True, 
        on_delete=models.SET_NULL,
        related_name='replies'
    )

    class Meta:
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['sender', 'receiver', 'created_at']),
            models.Index(fields=['receiver', 'is_read']),
        ]

    def __str__(self):
        return f"{self.sender.username} -> {self.receiver.username}: {self.content[:30]}"
    
    def mark_as_read(self):
        """Mark message as read."""
        if not self.is_read:
            self.is_read = True
            self.read_at = timezone.now()
            self.save(update_fields=['is_read', 'read_at'])
    
    def has_attachments(self):
        """Check if message has any attachments."""
        return self.attachments.exists()
    
    def get_reactions_summary(self):
        """Get a summary of reactions on this message."""
        reactions = self.reactions.values('emoji').annotate(
            count=models.Count('id')
        ).order_by('-count')
        return list(reactions)


class MessageAttachment(models.Model):
    """
    Attachments for chat messages: images, audio recordings, documents.
    """
    ATTACHMENT_TYPES = [
        ('image', 'Image'),
        ('audio', 'Audio'),
        ('document', 'Document'),
    ]
    
    ALLOWED_IMAGE_EXTENSIONS = ['jpg', 'jpeg', 'png', 'gif', 'webp']
    ALLOWED_AUDIO_EXTENSIONS = ['mp3', 'wav', 'ogg', 'webm', 'm4a']
    ALLOWED_DOCUMENT_EXTENSIONS = ['pdf', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx', 'txt', 'csv', 'zip', 'rar']
    
    message = models.ForeignKey(
        ChatMessage, 
        on_delete=models.CASCADE, 
        related_name='attachments'
    )
    attachment_type = models.CharField(max_length=20, choices=ATTACHMENT_TYPES)
    
    # File storage - can be local or Cloudinary
    file = models.FileField(upload_to=attachment_upload_path, null=True, blank=True)
    cloudinary_url = models.URLField(max_length=500, blank=True)  # For Cloudinary uploads
    cloudinary_public_id = models.CharField(max_length=255, blank=True)
    
    # File metadata
    original_filename = models.CharField(max_length=255)
    file_size = models.PositiveIntegerField(default=0)  # Size in bytes
    mime_type = models.CharField(max_length=100, blank=True)
    
    # For audio: duration in seconds
    duration = models.PositiveIntegerField(null=True, blank=True)
    
    # For images: dimensions
    width = models.PositiveIntegerField(null=True, blank=True)
    height = models.PositiveIntegerField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"{self.attachment_type}: {self.original_filename}"
    
    def get_url(self):
        """Get the URL to access this attachment."""
        if self.cloudinary_url:
            return self.cloudinary_url
        elif self.file:
            return self.file.url
        return None
    
    def get_extension(self):
        """Get the file extension."""
        return self.original_filename.split('.')[-1].lower() if '.' in self.original_filename else ''
    
    def get_icon_class(self):
        """Get Bootstrap icon class based on file type."""
        ext = self.get_extension()
        icon_map = {
            'pdf': 'bi-file-pdf',
            'doc': 'bi-file-word',
            'docx': 'bi-file-word',
            'xls': 'bi-file-excel',
            'xlsx': 'bi-file-excel',
            'ppt': 'bi-file-ppt',
            'pptx': 'bi-file-ppt',
            'txt': 'bi-file-text',
            'csv': 'bi-file-spreadsheet',
            'zip': 'bi-file-zip',
            'rar': 'bi-file-zip',
        }
        return icon_map.get(ext, 'bi-file-earmark')
    
    def get_human_size(self):
        """Get human-readable file size."""
        size = self.file_size
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} TB"
    
    @classmethod
    def get_type_from_extension(cls, filename):
        """Determine attachment type from filename."""
        ext = filename.split('.')[-1].lower() if '.' in filename else ''
        
        if ext in cls.ALLOWED_IMAGE_EXTENSIONS:
            return 'image'
        elif ext in cls.ALLOWED_AUDIO_EXTENSIONS:
            return 'audio'
        elif ext in cls.ALLOWED_DOCUMENT_EXTENSIONS:
            return 'document'
        return None
    
    @classmethod
    def is_allowed_extension(cls, filename):
        """Check if file extension is allowed."""
        ext = filename.split('.')[-1].lower() if '.' in filename else ''
        all_allowed = (
            cls.ALLOWED_IMAGE_EXTENSIONS + 
            cls.ALLOWED_AUDIO_EXTENSIONS + 
            cls.ALLOWED_DOCUMENT_EXTENSIONS
        )
        return ext in all_allowed


class MessageReaction(models.Model):
    """
    Emoji reactions to messages.
    Each user can have one reaction per message.
    """
    # Unique reaction emojis for Mososi
    REACTION_CHOICES = [
        ('fire', '🔥'),      # Fire/Hot
        ('heart', '💜'),     # Purple heart (brand color)
        ('laugh', '😂'),     # Laughing
        ('wow', '😮'),       # Surprised
        ('sad', '😢'),       # Sad
        ('clap', '👏'),      # Clapping
        ('think', '🤔'),     # Thinking
        ('rocket', '🚀'),    # Rocket
    ]
    
    message = models.ForeignKey(
        ChatMessage, 
        on_delete=models.CASCADE, 
        related_name='reactions'
    )
    user = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='chat_reactions'
    )
    emoji = models.CharField(max_length=20, choices=REACTION_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['message', 'user']  # One reaction per user per message
        ordering = ['created_at']

    def __str__(self):
        return f"{self.user.username} reacted {self.get_emoji_display()} to message {self.message.id}"
    
    def get_emoji_display(self):
        """Get the actual emoji character."""
        emoji_map = dict(self.REACTION_CHOICES)
        return emoji_map.get(self.emoji, self.emoji)


class MessageRequest(models.Model):
    """
    Message requests for users who have accept_message_requests enabled.
    Allows users to control who can message them without requiring mutual following.
    """
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected'),
    ]
    
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True)
    sender = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='sent_message_requests'
    )
    receiver = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='received_message_requests'
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        db_index=True
    )
    first_message = models.ForeignKey(
        ChatMessage,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='message_request'
    )
    created_at = models.DateField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        unique_together = ['sender', 'receiver']
        indexes = [
            models.Index(fields=['receiver', 'status']),
            models.Index(fields=['sender', 'receiver']),
        ]
    
    def __str__(self):
        return f"{self.sender.username} -> {self.receiver.username} ({self.status})"
    
    def accept(self):
        """Accept the message request."""
        self.status = 'accepted'
        self.save(update_fields=['status', 'updated_at'])
    
    def reject(self):
        """Reject the message request."""
        self.status = 'rejected'
        self.save(update_fields=['status', 'updated_at'])
    
    @classmethod
    def can_message(cls, sender, receiver):
        """
        Check if sender can message receiver.
        Returns True if:
        - They have an accepted message request
        - Or sender has an existing conversation with receiver (has sent messages before)
        """
        # Check if there's an accepted request
        has_accepted_request = cls.objects.filter(
            sender=sender,
            receiver=receiver,
            status='accepted'
        ).exists()
        
        if has_accepted_request:
            return True
        
        # Check if sender has sent messages to receiver before
        has_conversation = ChatMessage.objects.filter(
            sender=sender,
            receiver=receiver
        ).exists()
        
        return has_conversation
