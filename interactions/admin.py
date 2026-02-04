from django.contrib import admin
from .models import Tag, Mention

@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ('name', 'usage_count', 'created_at')
    search_fields = ('name',)
    ordering = ('-usage_count',)

@admin.register(Mention)
class MentionAdmin(admin.ModelAdmin):
    list_display = ('sender', 'receiver', 'content_type', 'created_at', 'is_read')
    list_filter = ('is_read', 'content_type')