
# accounts/models.py
from django.db import models
from django.contrib.auth.models import User

class Profile(models.Model):
    MALE = "M"
    FEMALE = "F"
    NOTSAYGENDER = "none"
    GENDER_CHOICES = [
        (MALE, "Male"),
        (FEMALE, "Female"),
        (NOTSAYGENDER, "Don't include my gender"),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE)
    gender = models.CharField(max_length=4, choices=GENDER_CHOICES, default=NOTSAYGENDER)
    bios = models.TextField(blank=True, default="")

    # 👇 New useful fields
    location = models.CharField(max_length=100, blank=True, null=True)
    country = models.CharField(max_length=100, blank=True, null=True)
    occupation = models.CharField(max_length=100, blank=True, null=True)
    birth_date = models.DateField(blank=True, null=True)
    website = models.URLField(blank=True, null=True)
    website_name = models.CharField(max_length=100, blank=True, null=True)
    
    # Phone number fields for global support
    country_code = models.CharField(
        max_length=5,
        blank=True,
        null=True,
        help_text="Country calling code (e.g., +1, +44, +91)"
    )
    phone_number = models.CharField(
        max_length=15,
        blank=True,
        null=True,
        help_text="Phone number without country code (7-15 digits)"
    )
    phone = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        unique=True,
        help_text="Full phone number with country code (e.g., +1234567890)"
    )
    phone_verified = models.BooleanField(default=False)
    phone_verified_at = models.DateTimeField(null=True, blank=True)
    allow_contact_discovery = models.BooleanField(
        default=True,
        help_text="Allow others to find you via phone number"
    )
    
    joined_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['country_code', 'phone_number'],
                name='unique_phone_globally',
                condition=models.Q(phone_number__isnull=False)
            )
        ]

    profile_picture = models.ImageField(
        upload_to="profile_pictures/",
        default="profile_pictures/default.jpg",
        blank=True
    )

    cover_photo = models.ImageField(
        upload_to="cover_photos/",
        default="cover_photos/default_cover.jpg",
        blank=True
    )

    # Social links (optional)
    facebook = models.URLField(blank=True, null=True)
    instagram = models.URLField(blank=True, null=True)
    twitter = models.URLField(blank=True, null=True)
    linkedin = models.URLField(blank=True, null=True)

    def __str__(self):
        return f"{self.user.username}'s profile"
    
    def get_profile_picture_url(self):
        """
        Get profile picture URL - supports both local and Cloudinary.
        Checks Cloudinary first (if UserMediaProfile exists), then falls back to local.
        """
        try:
            media_profile = self.user.media_profile
            if media_profile.profile_picture:
                return media_profile.profile_picture_url
        except Exception:
            pass
        
        # Fall back to local image
        if self.profile_picture and hasattr(self.profile_picture, 'url'):
            return self.profile_picture.url
        return '/static/images/default-avatar.png'
    
    def get_cover_photo_url(self):
        """
        Get cover photo URL - supports both local and Cloudinary.
        """
        try:
            media_profile = self.user.media_profile
            if media_profile.cover_photo:
                return media_profile.cover_photo_url
        except Exception:
            pass
        
        # Fall back to local image
        if self.cover_photo and hasattr(self.cover_photo, 'url'):
            return self.cover_photo.url
        return '/static/images/default-cover.jpg'


class CreatorInfo(models.Model):
    name = models.CharField(max_length=100, default="Redson Vincent Ngwira")
    photo = models.ImageField(upload_to='creator_photos/', blank=True, null=True, default='default-avatar.png')
    message = models.TextField(default="Let's stay connected and grow together through this amazing platform!")
    email = models.EmailField(default="support@example.com")
    phone = models.CharField(max_length=20, blank=True, null=True)
    facebook = models.URLField(blank=True, null=True)
    instagram = models.URLField(blank=True, null=True)
    twitter = models.URLField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class TermsOfService(models.Model):
    """
    Terms of Service document with versioning support.
    Only one active version should exist at a time.
    """
    title = models.CharField(max_length=200, default="Terms of Service")
    version = models.CharField(max_length=20, default="1.0")
    content = models.TextField(help_text="Full terms content. Supports HTML.")
    is_active = models.BooleanField(default=True, help_text="Only one active version should exist")
    effective_date = models.DateField(help_text="Date when these terms become effective")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='created_terms')

    class Meta:
        verbose_name = "Terms of Service"
        verbose_name_plural = "Terms of Service"
        ordering = ['-effective_date', '-created_at']

    def __str__(self):
        return f"{self.title} v{self.version} ({'Active' if self.is_active else 'Inactive'})"

    def save(self, *args, **kwargs):
        # If making this active, deactivate all others
        if self.is_active:
            TermsOfService.objects.filter(is_active=True).exclude(pk=self.pk).update(is_active=False)
        super().save(*args, **kwargs)

    @classmethod
    def get_active(cls):
        """Get the currently active terms."""
        return cls.objects.filter(is_active=True).first()


class PrivacyPolicy(models.Model):
    """
    Privacy Policy document with versioning support.
    Only one active version should exist at a time.
    """
    title = models.CharField(max_length=200, default="Privacy Policy")
    version = models.CharField(max_length=20, default="1.0")
    content = models.TextField(help_text="Full privacy policy content. Supports HTML.")
    is_active = models.BooleanField(default=True, help_text="Only one active version should exist")
    effective_date = models.DateField(help_text="Date when this policy becomes effective")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='created_privacy_policies')

    class Meta:
        verbose_name = "Privacy Policy"
        verbose_name_plural = "Privacy Policies"
        ordering = ['-effective_date', '-created_at']

    def __str__(self):
        return f"{self.title} v{self.version} ({'Active' if self.is_active else 'Inactive'})"

    def save(self, *args, **kwargs):
        # If making this active, deactivate all others
        if self.is_active:
            PrivacyPolicy.objects.filter(is_active=True).exclude(pk=self.pk).update(is_active=False)
        super().save(*args, **kwargs)

    @classmethod
    def get_active(cls):
        """Get the currently active privacy policy."""
        return cls.objects.filter(is_active=True).first()




