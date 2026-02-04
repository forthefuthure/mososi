from django.db import models
from django.contrib.auth.models import User

class MediaPost(models.Model):
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='entertainment_posts')
    caption = models.TextField(blank=True)
    media_file = models.FileField(upload_to='entertainment/media/')
    thumbnail = models.ImageField(upload_to='entertainment/thumbnails/', blank=True, null=True)
    media_type = models.CharField(max_length=20, choices=[('image', 'Image'), ('video', 'Video')], default='image')
    
    # Advanced Metadata for Global Competitiveness
    duration = models.FloatField(default=0.0) # Seconds
    music_track = models.CharField(max_length=255, blank=True, default="Original Audio")
    category = models.CharField(max_length=50, default='General')
    
    # Interaction Metrics
    likes = models.ManyToManyField(User, related_name='liked_media', blank=True)
    views_count = models.IntegerField(default=0)
    shares_count = models.IntegerField(default=0)
    
    # Trends Metadata
    is_trending = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def get_absolute_url(self):
        return f"/feed/entertainment/#post-{self.id}"

    def total_likes(self):
        return self.likes.count()

    def __str__(self):
        return f"[Ent] {self.caption[:30]} by {self.author.username}"

class MediaComment(models.Model):
    post = models.ForeignKey(MediaPost, on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.author.username} on {self.post.id}"
