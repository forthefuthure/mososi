from django.contrib import admin
from .models import CloudinaryMedia, UserMediaProfile


@admin.register(CloudinaryMedia)
class CloudinaryMediaAdmin(admin.ModelAdmin):
    list_display = ['id', 'purpose', 'resource_type', 'uploaded_by', 'created_at']
    list_filter = ['purpose', 'resource_type', 'created_at']
    search_fields = ['public_id', 'uploaded_by__username']
    readonly_fields = ['public_id', 'secure_url', 'created_at', 'updated_at']
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('Cloudinary Info', {
            'fields': ('public_id', 'secure_url', 'resource_type', 'format')
        }),
        ('Dimensions', {
            'fields': ('width', 'height', 'bytes', 'duration')
        }),
        ('Organization', {
            'fields': ('folder', 'tags', 'purpose')
        }),
        ('Ownership', {
            'fields': ('uploaded_by',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at')
        }),
    )


@admin.register(UserMediaProfile)
class UserMediaProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'profile_picture', 'cover_photo']
    search_fields = ['user__username']
    raw_id_fields = ['user', 'profile_picture', 'cover_photo']
