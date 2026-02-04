"""
Media Storage Models

These models store Cloudinary metadata after direct uploads.
The actual files are stored on Cloudinary, we only keep references.
"""

from django.db import models
from django.contrib.auth.models import User
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType


class CloudinaryMedia(models.Model):
    """
    Stores metadata for media uploaded to Cloudinary.
    
    This model is used to track all uploaded media and can be
    linked to any other model using GenericForeignKey.
    """
    
    RESOURCE_TYPES = [
        ('image', 'Image'),
        ('video', 'Video'),
        ('raw', 'Raw File'),
    ]
    
    MEDIA_PURPOSES = [
        ('profile_picture', 'Profile Picture'),
        ('cover_photo', 'Cover Photo'),
        ('post_image', 'Post Image'),
        ('post_video', 'Post Video'),
        ('channel_thumbnail', 'Channel Thumbnail'),
        ('message_attachment', 'Message Attachment'),
        ('other', 'Other'),
    ]
    
    # Cloudinary identifiers
    public_id = models.CharField(max_length=255, unique=True, db_index=True)
    secure_url = models.URLField(max_length=500)
    resource_type = models.CharField(max_length=20, choices=RESOURCE_TYPES, default='image')
    format = models.CharField(max_length=20, blank=True)  # jpg, png, mp4, etc.
    
    # Dimensions and size
    width = models.PositiveIntegerField(null=True, blank=True)
    height = models.PositiveIntegerField(null=True, blank=True)
    bytes = models.PositiveIntegerField(null=True, blank=True)  # File size in bytes
    duration = models.FloatField(null=True, blank=True)  # For videos (seconds)
    
    # Organization
    folder = models.CharField(max_length=255, blank=True)
    tags = models.JSONField(default=list, blank=True)
    purpose = models.CharField(max_length=50, choices=MEDIA_PURPOSES, default='other')
    
    # Ownership
    uploaded_by = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='uploaded_media'
    )
    
    # Generic relation to attach to any model
    content_type = models.ForeignKey(
        ContentType, 
        on_delete=models.CASCADE, 
        null=True, 
        blank=True
    )
    object_id = models.PositiveIntegerField(null=True, blank=True)
    content_object = GenericForeignKey('content_type', 'object_id')
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Additional Cloudinary data
    version = models.CharField(max_length=50, blank=True)
    signature = models.CharField(max_length=100, blank=True)
    etag = models.CharField(max_length=100, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Cloudinary Media'
        verbose_name_plural = 'Cloudinary Media'
        indexes = [
            models.Index(fields=['uploaded_by', 'purpose']),
            models.Index(fields=['content_type', 'object_id']),
        ]
    
    def __str__(self):
        return f"{self.purpose}: {self.public_id}"
    
    @property
    def url(self):
        """Alias for secure_url."""
        return self.secure_url
    
    @property
    def thumbnail_url(self):
        """Get a thumbnail version of the media."""
        from .cloudinary_utils import build_thumbnail_url
        return build_thumbnail_url(self.public_id)
    
    @property
    def responsive_url(self):
        """Get a responsive version with auto optimization."""
        from .cloudinary_utils import build_responsive_url
        return build_responsive_url(self.public_id)
    
    def get_transformed_url(self, **transformations):
        """Get a URL with custom transformations."""
        from .cloudinary_utils import build_url
        return build_url(self.public_id, **transformations)
    
    def delete(self, *args, **kwargs):
        """Delete from Cloudinary when model is deleted."""
        from .cloudinary_utils import delete_asset
        try:
            delete_asset(self.public_id, self.resource_type)
        except Exception as e:
            # Log but don't prevent deletion
            print(f"Warning: Could not delete from Cloudinary: {e}")
        super().delete(*args, **kwargs)
    
    @classmethod
    def create_from_upload_response(cls, response: dict, user: User, purpose: str = 'other', **kwargs):
        """
        Create a CloudinaryMedia instance from Cloudinary upload response.
        
        Args:
            response: The response dictionary from Cloudinary
            user: The user who uploaded the media
            purpose: The purpose of this media
            **kwargs: Additional fields (content_type, object_id, etc.)
            
        Returns:
            CloudinaryMedia instance
        """
        return cls.objects.create(
            public_id=response.get('public_id'),
            secure_url=response.get('secure_url'),
            resource_type=response.get('resource_type', 'image'),
            format=response.get('format', ''),
            width=response.get('width'),
            height=response.get('height'),
            bytes=response.get('bytes'),
            duration=response.get('duration'),
            folder=response.get('folder', ''),
            tags=response.get('tags', []),
            version=str(response.get('version', '')),
            signature=response.get('signature', ''),
            etag=response.get('etag', ''),
            uploaded_by=user,
            purpose=purpose,
            **kwargs
        )


class UserMediaProfile(models.Model):
    """
    Links user profile pictures and cover photos to CloudinaryMedia.
    One-to-one with User model.
    """
    
    user = models.OneToOneField(
        User, 
        on_delete=models.CASCADE, 
        related_name='media_profile'
    )
    
    profile_picture = models.ForeignKey(
        CloudinaryMedia,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='profile_picture_for'
    )
    
    cover_photo = models.ForeignKey(
        CloudinaryMedia,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='cover_photo_for'
    )
    
    def __str__(self):
        return f"Media profile for {self.user.username}"
    
    @property
    def profile_picture_url(self):
        """Get profile picture URL or default."""
        if self.profile_picture:
            return self.profile_picture.get_transformed_url(
                width=200, height=200, crop='fill', gravity='face'
            )
        return '/static/images/default-avatar.png'
    
    @property
    def cover_photo_url(self):
        """Get cover photo URL or default."""
        if self.cover_photo:
            return self.cover_photo.get_transformed_url(
                width=1200, height=400, crop='fill'
            )
        return '/static/images/default-cover.jpg'
