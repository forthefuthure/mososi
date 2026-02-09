import uuid
from django.db import models
from django.contrib.auth.models import User

from django.urls import reverse

class KnowledgePost(models.Model):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True)
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='knowledge_posts')
    question = models.CharField(max_length=500)
    context_details = models.TextField(blank=True)
    topic = models.CharField(max_length=100, default='General')
    
    # Educational Metadata
    is_solved = models.BooleanField(default=False)
    upvoted_by = models.ManyToManyField(User, related_name='upvoted_questions', blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def get_absolute_url(self):
        return reverse('learn_feed:question_detail', args=[self.id])

    @property
    def upvotes(self):
        return self.upvoted_by.count()

    def __str__(self):
        return f"[Learn] {self.question[:50]}"

class Answer(models.Model):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True)
    post = models.ForeignKey(KnowledgePost, on_delete=models.CASCADE, related_name='answers')
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    content = models.TextField()
    is_correct = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
