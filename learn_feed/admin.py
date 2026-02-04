from django.contrib import admin
from .models import KnowledgePost, Answer

@admin.register(KnowledgePost)
class KnowledgePostAdmin(admin.ModelAdmin):
    list_display = ('question', 'author', 'topic', 'is_solved', 'upvotes', 'created_at')
    list_filter = ('is_solved', 'topic')
    search_fields = ('question', 'context_details', 'author__username')

@admin.register(Answer)
class AnswerAdmin(admin.ModelAdmin):
    list_display = ('author', 'post', 'is_correct', 'created_at')
    list_filter = ('is_correct',)