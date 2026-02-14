from django.db import models
from django.contrib.auth.models import User


class Badge(models.Model):
    """
    Verification badges that can be assigned to users.
    Extensible - can add more badge types in future.
    """
    BADGE_TYPES = [
        ('verified', 'Verified'),  # Blue checkmark like Twitter
        ('premium', 'Premium'),    # Gold/paid badge
        ('official', 'Official'),  # Organization accounts
        ('moderator', 'Moderator'), # Platform moderators
    ]
    
    name = models.CharField(max_length=50)
    badge_type = models.CharField(max_length=20, choices=BADGE_TYPES, default='verified')
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=50, default='bi-check-circle-fill')  # Bootstrap icon
    color = models.CharField(max_length=20, default='#1d9bf0')  # Hex color
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['badge_type', 'name']
    
    def __str__(self):
        return f"{self.name} ({self.badge_type})"


class UserVerification(models.Model):
    """
    Tracks which badges are assigned to which users.
    One user can have multiple badges.
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='verifications')
    badge = models.ForeignKey(Badge, on_delete=models.CASCADE, related_name='user_verifications')
    assigned_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_verifications')
    assigned_at = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True, help_text="Admin notes about this verification")
    
    class Meta:
        unique_together = ['user', 'badge']  # One badge type per user
        ordering = ['-assigned_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.badge.name}"


class VerificationRequest(models.Model):
    """
    Optional: Users can request verification (like Twitter Blue)
    """
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='verification_requests')
    requested_badge = models.ForeignKey(Badge, on_delete=models.CASCADE)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    reason = models.TextField(help_text="Why should this user be verified?")
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_requests')
    reviewed_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.requested_badge.name} ({self.status})"
