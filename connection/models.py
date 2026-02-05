from django.db import models
from django.contrib.auth.models import User

class Link(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected'),
    ]

    sender = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='sent_links'
    )
    receiver = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='received_links'
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('sender', 'receiver')
        ordering = ['-created_at']
        indexes = [
            # Index for finding accepted connections (most common query)
            models.Index(fields=['sender', 'status']),
            models.Index(fields=['receiver', 'status']),
            # Index for pending requests
            models.Index(fields=['receiver', 'status', '-created_at']),
        ]

    def __str__(self):
        return f"{self.sender.username} → {self.receiver.username} ({self.status})"


# Legacy Message model - Consider migrating to chat.ChatMessage
# This is kept for backwards compatibility

class Message(models.Model):
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    receiver = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_messages')
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False, db_index=True)
    
    # Soft delete flags
    is_hidden_sender = models.BooleanField(default=False)
    is_hidden_receiver = models.BooleanField(default=False)

    class Meta:
        ordering = ['created_at']
        indexes = [
            # Index for conversation queries
            models.Index(fields=['sender', 'receiver', '-created_at']),
            # Index for unread message counts
            models.Index(fields=['receiver', 'is_read']),
        ]

    def __str__(self):
        return f"{self.sender.username} → {self.receiver.username}"


