from django.contrib import admin
from .models import BusinessPost, CompanyProfile, BusinessApplication, SavedSearch

@admin.register(CompanyProfile)
class CompanyProfileAdmin(admin.ModelAdmin):
    list_display = ('company_name', 'owner', 'industry', 'verified', 'follower_count', 'created_at')
    list_filter = ('verified', 'industry', 'company_size')
    search_fields = ('company_name', 'owner__username', 'industry')
    readonly_fields = ('created_at', 'updated_at')

@admin.register(BusinessPost)
class BusinessPostAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'company', 'industry', 'opportunity_type', 'is_featured', 'is_premium', 'applications_count', 'views_count', 'created_at')
    list_filter = ('opportunity_type', 'is_collaboration_open', 'industry', 'is_featured', 'is_premium', 'work_type', 'currency')
    search_fields = ('title', 'description', 'author__username', 'company__company_name')
    readonly_fields = ('views_count', 'applications_count', 'engagement_score', 'created_at', 'updated_at')
    fieldsets = (
        ('Basic Information', {
            'fields': ('author', 'company', 'title', 'description', 'industry')
        }),
        ('Opportunity Details', {
            'fields': ('opportunity_type', 'is_collaboration_open', 'work_type', 'location', 'timeline', 'application_deadline')
        }),
        ('Budget & Compensation', {
            'fields': ('budget_min', 'budget_max', 'currency', 'benefits')
        }),
        ('Requirements', {
            'fields': ('required_skills', 'preferred_qualifications', 'positions_available')
        }),
        ('Media', {
            'fields': ('image', 'video_url')
        }),
        ('Visibility', {
            'fields': ('is_featured', 'is_premium')
        }),
        ('Statistics', {
            'fields': ('views_count', 'applications_count', 'engagement_score', 'created_at', 'updated_at')
        }),
    )

@admin.register(BusinessApplication)
class BusinessApplicationAdmin(admin.ModelAdmin):
    list_display = ('applicant', 'post', 'status', 'created_at', 'updated_at')
    list_filter = ('status', 'created_at')
    search_fields = ('applicant__username', 'post__title')
    readonly_fields = ('created_at', 'updated_at')

@admin.register(SavedSearch)
class SavedSearchAdmin(admin.ModelAdmin):
    list_display = ('user', 'name', 'email_alerts', 'created_at')
    list_filter = ('email_alerts', 'created_at')
    search_fields = ('user__username', 'name')