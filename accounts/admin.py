from django.contrib import admin
from . import models


class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'gender', "bios")


class TermsOfServiceAdmin(admin.ModelAdmin):
    list_display = ('title', 'version', 'is_active', 'effective_date', 'created_at', 'created_by')
    list_filter = ('is_active', 'effective_date', 'created_at')
    search_fields = ('title', 'version', 'content')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        ('Basic Information', {
            'fields': ('title', 'version', 'is_active', 'effective_date')
        }),
        ('Content', {
            'fields': ('content',),
            'description': 'Enter the full terms of service content. HTML is supported.'
        }),
        ('Metadata', {
            'fields': ('created_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def save_model(self, request, obj, form, change):
        if not change:  # Only set created_by on creation
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


class PrivacyPolicyAdmin(admin.ModelAdmin):
    list_display = ('title', 'version', 'is_active', 'effective_date', 'created_at', 'created_by')
    list_filter = ('is_active', 'effective_date', 'created_at')
    search_fields = ('title', 'version', 'content')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        ('Basic Information', {
            'fields': ('title', 'version', 'is_active', 'effective_date')
        }),
        ('Content', {
            'fields': ('content',),
            'description': 'Enter the full privacy policy content. HTML is supported.'
        }),
        ('Metadata', {
            'fields': ('created_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def save_model(self, request, obj, form, change):
        if not change:  # Only set created_by on creation
            obj.created_by = request.user
        super().save_model(request, obj, form, change)


admin.site.register(models.Profile, ProfileAdmin)
admin.site.register(models.CreatorInfo)
admin.site.register(models.TermsOfService, TermsOfServiceAdmin)
admin.site.register(models.PrivacyPolicy, PrivacyPolicyAdmin)