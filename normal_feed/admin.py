from django.contrib import admin
from .models import NormalPost, Comment

@admin.register(NormalPost)
class NormalPostAdmin(admin.ModelAdmin):
    list_display = ('author', 'content_preview', 'created_at', 'engagement_score')
    search_fields = ('content', 'author__username')
    list_filter = ('created_at',)
    
    def content_preview(self, obj):
        return obj.content[:50]

@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ('author', 'post', 'text', 'created_at')
    search_fields = ('text', 'author__username')