from django.contrib import admin
from .models import MediaPost

@admin.register(MediaPost)
class MediaPostAdmin(admin.ModelAdmin):
    list_display = ('caption', 'author', 'media_type', 'is_trending', 'views_count', 'created_at')
    list_filter = ('media_type', 'is_trending')
    search_fields = ('caption', 'author__username')