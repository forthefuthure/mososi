from django.contrib import admin
from .models import Channel, LiveSession, LiveComment

@admin.register(Channel)
class ChannelAdmin(admin.ModelAdmin):
    list_display = ('name', 'unique_number', 'owner', 'created_at', 'get_follower_count')
    list_filter = ('created_at',)
    search_fields = ('name', 'owner__username', 'unique_number')
    readonly_fields = ('unique_number', 'created_at', 'updated_at')
    
    def get_follower_count(self, obj):
        return obj.followers.count()
    get_follower_count.short_description = 'Followers'

@admin.register(LiveSession)
class LiveSessionAdmin(admin.ModelAdmin):
    list_display = ('title', 'channel', 'host', 'is_active', 'camera_count', 'created_at')
    list_filter = ('is_active', 'created_at')
    search_fields = ('title', 'host__username', 'channel__name')
    readonly_fields = ('livekit_room_name', 'created_at')

@admin.register(LiveComment)
class LiveCommentAdmin(admin.ModelAdmin):
    list_display = ('author', 'session', 'text', 'created_at')
    search_fields = ('author__username', 'session__title', 'text')