"""
Chat Admin Configuration
"""

from django.contrib import admin
from .models import ChatMessage, MessageAttachment, MessageReaction


class MessageAttachmentInline(admin.TabularInline):
    """Inline display of attachments in message admin."""
    model = MessageAttachment
    extra = 0
    readonly_fields = ('get_url', 'created_at')
    fields = ('attachment_type', 'original_filename', 'file_size', 'get_url', 'created_at')


class MessageReactionInline(admin.TabularInline):
    """Inline display of reactions in message admin."""
    model = MessageReaction
    extra = 0
    readonly_fields = ('created_at',)


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    """Admin configuration for ChatMessage."""
    list_display = (
        'id', 'sender', 'receiver', 'content_preview', 
        'has_attachments', 'is_read', 'created_at'
    )
    list_filter = ('is_read', 'is_deleted', 'created_at')
    search_fields = (
        'sender__username', 'receiver__username', 
        'sender__email', 'receiver__email', 'content'
    )
    raw_id_fields = ('sender', 'receiver', 'reply_to')
    readonly_fields = ('created_at', 'updated_at', 'read_at')
    inlines = [MessageAttachmentInline, MessageReactionInline]
    date_hierarchy = 'created_at'
    ordering = ('-created_at',)
    
    fieldsets = (
        (None, {
            'fields': ('sender', 'receiver', 'content')
        }),
        ('Reply', {
            'fields': ('reply_to',),
            'classes': ('collapse',)
        }),
        ('Status', {
            'fields': ('is_read', 'read_at', 'is_hidden_sender', 'is_hidden_receiver', 'is_deleted')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def content_preview(self, obj):
        """Show truncated content preview."""
        if obj.content:
            return obj.content[:50] + '...' if len(obj.content) > 50 else obj.content
        return '[Attachment]'
    content_preview.short_description = 'Content'
    
    def has_attachments(self, obj):
        """Check if message has attachments."""
        return obj.attachments.exists()
    has_attachments.boolean = True
    has_attachments.short_description = 'Attachments'


@admin.register(MessageAttachment)
class MessageAttachmentAdmin(admin.ModelAdmin):
    """Admin configuration for MessageAttachment."""
    list_display = (
        'id', 'message', 'attachment_type', 'original_filename', 
        'get_human_size', 'created_at'
    )
    list_filter = ('attachment_type', 'created_at')
    search_fields = ('original_filename', 'message__sender__username')
    raw_id_fields = ('message',)
    readonly_fields = ('created_at', 'get_url')
    ordering = ('-created_at',)


@admin.register(MessageReaction)
class MessageReactionAdmin(admin.ModelAdmin):
    """Admin configuration for MessageReaction."""
    list_display = ('id', 'message', 'user', 'emoji', 'get_emoji_display', 'created_at')
    list_filter = ('emoji', 'created_at')
    search_fields = ('user__username', 'message__content')
    raw_id_fields = ('message', 'user')
    readonly_fields = ('created_at',)
    ordering = ('-created_at',)
