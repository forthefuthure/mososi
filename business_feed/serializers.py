from rest_framework import serializers
from .models import BusinessPost, CompanyProfile, BusinessApplication, SavedSearch
from accounts.serializers import UserSerializer

class CompanyProfileSerializer(serializers.ModelSerializer):
    follower_count = serializers.SerializerMethodField()
    is_following = serializers.SerializerMethodField()
    logo_url = serializers.SerializerMethodField()

    class Meta:
        model = CompanyProfile
        fields = (
            'id', 'company_name', 'company_logo', 'logo_url', 'description', 'industry',
            'company_size', 'website', 'location', 'country', 'verified', 'follower_count',
            'is_following', 'created_at'
        )

    def get_follower_count(self, obj):
        return obj.follower_count()

    def get_is_following(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.followers.filter(id=request.user.id).exists()
        return False

    def get_logo_url(self, obj):
        if obj.company_logo:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.company_logo.url)
            return obj.company_logo.url
        return None


class BusinessPostSerializer(serializers.ModelSerializer):
    author = UserSerializer(read_only=True)
    company = CompanyProfileSerializer(read_only=True)
    is_saved = serializers.SerializerMethodField()
    has_applied = serializers.SerializerMethodField()
    application_status = serializers.SerializerMethodField()
    is_deadline_soon = serializers.SerializerMethodField()
    is_expired = serializers.SerializerMethodField()
    image_url = serializers.SerializerMethodField()
    budget_display = serializers.SerializerMethodField()

    class Meta:
        model = BusinessPost
        fields = (
            'id', 'author', 'company', 'title', 'description', 'industry',
            'opportunity_type', 'is_collaboration_open', 'budget_min', 'budget_max',
            'currency', 'budget_display', 'work_type', 'location', 'required_skills',
            'preferred_qualifications', 'timeline', 'application_deadline',
            'positions_available', 'benefits', 'is_featured', 'is_premium',
            'image', 'image_url', 'video_url', 'views_count', 'applications_count',
            'is_saved', 'has_applied', 'application_status', 'is_deadline_soon',
            'is_expired', 'created_at', 'updated_at', 'engagement_score'
        )
        read_only_fields = ('views_count', 'applications_count', 'engagement_score', 'created_at', 'updated_at')

    def get_is_saved(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.saved_by.filter(id=request.user.id).exists()
        return False

    def get_has_applied(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return BusinessApplication.objects.filter(post=obj, applicant=request.user).exists()
        return False

    def get_application_status(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            try:
                application = BusinessApplication.objects.get(post=obj, applicant=request.user)
                return application.status
            except BusinessApplication.DoesNotExist:
                return None
        return None

    def get_is_deadline_soon(self, obj):
        return obj.is_deadline_soon()

    def get_is_expired(self, obj):
        return obj.is_expired()

    def get_image_url(self, obj):
        if obj.image:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.image.url)
            return obj.image.url
        return None

    def get_budget_display(self, obj):
        if obj.budget_min and obj.budget_max:
            return f"{obj.currency} {obj.budget_min:,.0f} - {obj.budget_max:,.0f}"
        elif obj.budget_min:
            return f"{obj.currency} {obj.budget_min:,.0f}+"
        return None


class BusinessApplicationSerializer(serializers.ModelSerializer):
    applicant = UserSerializer(read_only=True)
    post = BusinessPostSerializer(read_only=True)
    resume_url = serializers.SerializerMethodField()

    class Meta:
        model = BusinessApplication
        fields = (
            'id', 'post', 'applicant', 'cover_letter', 'resume', 'resume_url',
            'portfolio_url', 'status', 'notes', 'admin_notes', 'created_at', 'updated_at'
        )
        read_only_fields = ('created_at', 'updated_at')

    def get_resume_url(self, obj):
        if obj.resume:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.resume.url)
            return obj.resume.url
        return None


class SavedSearchSerializer(serializers.ModelSerializer):
    class Meta:
        model = SavedSearch
        fields = ('id', 'name', 'search_params', 'email_alerts', 'last_notified', 'created_at')
        read_only_fields = ('last_notified', 'created_at')
