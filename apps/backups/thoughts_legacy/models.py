from django.db import models
from django.contrib.auth.models import User
from posts.models import Post

class Thought(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="thoughts")
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    content = models.TextField(max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']  # latest first

    def __str__(self):
        return f"{self.user.username} thought on {self.post.title}"
