from django.contrib import admin
from .models import Badge, UserVerification, VerificationRequest


@admin.register(Badge)
class BadgeAdmin(admin.ModelAdmin):
    list_display = ['name', 'badge_type', 'icon', 'color', 'is_active']
    list_filter = ['badge_type', 'is_active']
    search_fields = ['name', 'description']


@admin.register(UserVerification)
class UserVerificationAdmin(admin.ModelAdmin):
    list_display = ['user', 'badge', 'assigned_by', 'assigned_at']
    list_filter = ['badge__badge_type', 'assigned_at']
    search_fields = ['user__username', 'user__email', 'badge__name']
    autocomplete_fields = ['user', 'badge', 'assigned_by']


@admin.register(VerificationRequest)
class VerificationRequestAdmin(admin.ModelAdmin):
    list_display = ['user', 'requested_badge', 'status', 'created_at', 'reviewed_at']
    list_filter = ['status', 'requested_badge__badge_type', 'created_at']
    search_fields = ['user__username', 'user__email', 'reason']
    actions = ['approve_requests', 'reject_requests']
    
    def approve_requests(self, request, queryset):
        """Bulk approve verification requests"""
        for req in queryset.filter(status='pending'):
            req.status = 'approved'
            req.reviewed_by = request.user
            req.save()
            
            # Create the actual verification
            UserVerification.objects.get_or_create(
                user=req.user,
                badge=req.requested_badge,
                defaults={'assigned_by': request.user}
            )
    approve_requests.short_description = "Approve selected requests"
    
    def reject_requests(self, request, queryset):
        """Bulk reject verification requests"""
        queryset.filter(status='pending').update(
            status='rejected',
            reviewed_by=request.user
        )
    reject_requests.short_description = "Reject selected requests"
