import uuid
from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from django.utils import timezone

class CompanyProfile(models.Model):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True)
    """Company/Business profile for organizations posting opportunities"""
    owner = models.OneToOneField(User, on_delete=models.CASCADE, related_name='company_profile')
    company_name = models.CharField(max_length=255)
    company_logo = models.ImageField(upload_to='company_logos/', blank=True, null=True)
    description = models.TextField(blank=True)
    industry = models.CharField(max_length=100, blank=True)
    company_size = models.CharField(max_length=50, choices=[
        ('1-10', '1-10 employees'),
        ('11-50', '11-50 employees'),
        ('51-200', '51-200 employees'),
        ('201-500', '201-500 employees'),
        ('501-1000', '501-1000 employees'),
        ('1000+', '1000+ employees'),
    ], blank=True)
    website = models.URLField(blank=True)
    location = models.CharField(max_length=255, blank=True)
    country = models.CharField(max_length=100, blank=True)
    verified = models.BooleanField(default=False, help_text="Verified business badge")
    followers = models.ManyToManyField(User, related_name='followed_companies', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.company_name}"

    def follower_count(self):
        return self.followers.count()


class BusinessPost(models.Model):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True)
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='business_posts')
    company = models.ForeignKey(CompanyProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name='posts')
    title = models.CharField(max_length=255)
    description = models.TextField()
    industry = models.CharField(max_length=100, blank=True)
    
    # Business Metadata
    is_collaboration_open = models.BooleanField(default=True)
    opportunity_type = models.CharField(max_length=50, choices=[
        ('partnership', 'Partnership'),
        ('investment', 'Investment'),
        ('hiring', 'Hiring'),
        ('service', 'Service Offering')
    ], default='partnership')
    
    # Enhanced Fields
    budget_min = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0)])
    budget_max = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0)])
    currency = models.CharField(max_length=3, default='USD', choices=[
        ('USD', 'USD ($)'),
        ('EUR', 'EUR (€)'),
        ('GBP', 'GBP (£)'),
        ('NGN', 'NGN (₦)'),
        ('KES', 'KES (KSh)'),
        ('ZAR', 'ZAR (R)'),
        ('INR', 'INR (₹)'),
        ('CNY', 'CNY (¥)'),
    ])
    work_type = models.CharField(max_length=20, choices=[
        ('remote', 'Remote'),
        ('hybrid', 'Hybrid'),
        ('onsite', 'On-site'),
        ('flexible', 'Flexible'),
    ], blank=True)
    location = models.CharField(max_length=255, blank=True, help_text="City, Country or 'Remote'")
    required_skills = models.JSONField(default=list, blank=True, help_text="List of required skills")
    preferred_qualifications = models.TextField(blank=True)
    timeline = models.CharField(max_length=100, blank=True, help_text="e.g., '3 months', 'Immediate', 'Q1 2024'")
    application_deadline = models.DateTimeField(null=True, blank=True)
    positions_available = models.IntegerField(default=1, validators=[MinValueValidator(1)])
    benefits = models.TextField(blank=True, help_text="Benefits package description")
    is_featured = models.BooleanField(default=False, help_text="Featured posts appear at top of feed")
    is_premium = models.BooleanField(default=False, help_text="Premium posts have extended visibility")
    
    # Media
    image = models.ImageField(upload_to='business_posts/', blank=True, null=True)
    video_url = models.URLField(blank=True, null=True)
    
    # Engagement
    saved_by = models.ManyToManyField(User, related_name='saved_business_posts', blank=True)
    views_count = models.IntegerField(default=0)
    applications_count = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    engagement_score = models.IntegerField(default=0)

    class Meta:
        ordering = ['-is_featured', '-created_at']
        indexes = [
            models.Index(fields=['opportunity_type', 'industry']),
            models.Index(fields=['is_featured', 'created_at']),
            models.Index(fields=['application_deadline']),
        ]

    def get_absolute_url(self):
        return f"/feed/business/#post-{self.id}"

    def __str__(self):
        return f"[Business] {self.title} by {self.author.username}"

    def is_deadline_soon(self):
        """Check if application deadline is within 7 days"""
        if not self.application_deadline:
            return False
        return (self.application_deadline - timezone.now()).days <= 7

    def is_expired(self):
        """Check if application deadline has passed"""
        if not self.application_deadline:
            return False
        return self.application_deadline < timezone.now()

    def increment_views(self):
        """Increment view count"""
        self.views_count += 1
        self.save(update_fields=['views_count'])


class BusinessApplication(models.Model):
    """Track applications to business opportunities"""
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True)
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('reviewing', 'Under Review'),
        ('shortlisted', 'Shortlisted'),
        ('interview', 'Interview Scheduled'),
        ('rejected', 'Rejected'),
        ('accepted', 'Accepted'),
        ('withdrawn', 'Withdrawn'),
    ]

    post = models.ForeignKey(BusinessPost, on_delete=models.CASCADE, related_name='applications')
    applicant = models.ForeignKey(User, on_delete=models.CASCADE, related_name='business_applications')
    cover_letter = models.TextField(blank=True)
    resume = models.FileField(upload_to='applications/resumes/', blank=True, null=True)
    portfolio_url = models.URLField(blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    notes = models.TextField(blank=True, help_text="Internal notes for applicant")
    admin_notes = models.TextField(blank=True, help_text="Internal notes for post author")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ['post', 'applicant']  # One application per user per post

    def __str__(self):
        return f"{self.applicant.username} applied to {self.post.title}"


class SavedSearch(models.Model):
    """Saved searches with alerts for users"""
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='saved_searches')
    name = models.CharField(max_length=100)
    search_params = models.JSONField(default=dict, help_text="Stored search filters")
    email_alerts = models.BooleanField(default=True)
    last_notified = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username}'s search: {self.name}"