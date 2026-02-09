import uuid
from django.db import models
from django.contrib.auth.models import User

class NormalPost(models.Model):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True)
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='normal_posts')
    content = models.TextField(blank=True)
    image = models.ImageField(upload_to='normal_feed/images/', blank=True, null=True)
    
    # Cloudinary media reference (for Railway deployment)
    cloudinary_image = models.ForeignKey(
        'media_storage.CloudinaryMedia',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='normal_posts'
    )
    
    # Metadata for Layered Feed Algorithm
    created_at = models.DateTimeField(auto_now_add=True)  # "Fresh" layer
    last_interaction = models.DateTimeField(auto_now=True) # "Active" layer
    engagement_score = models.IntegerField(default=0)      # "Evergreen" layer

    # Interactions
    likes = models.ManyToManyField(User, related_name='liked_normal_posts', blank=True)
    
    # New: Bookmarks for save posts feature
    bookmarked_by = models.ManyToManyField(User, related_name='bookmarked_posts', blank=True)
    
    # New: Feeling/Mood feature
    FEELING_CHOICES = [
        ('', 'None'),
        ('happy', 'Happy'),
        ('excited', 'Excited'),
        ('grateful', 'Grateful'),
        ('blessed', 'Blessed'),
        ('loved', 'Loved'),
        ('relaxed', 'Relaxed'),
        ('motivated', 'Motivated'),
        ('thoughtful', 'Thoughtful'),
        ('curious', 'Curious'),
        ('sad', 'Sad'),
        ('angry', 'Angry'),
    ]
    feeling = models.CharField(max_length=20, blank=True, choices=FEELING_CHOICES)
    
    # New: Location tagging
    location = models.CharField(max_length=255, blank=True)
    
    # Visibility settings (like X/Twitter)
    VISIBILITY_CHOICES = [
        ('public', 'Public'),
        ('followers', 'Followers only'),
        ('private', 'Only me'),
    ]
    visibility = models.CharField(
        max_length=20, 
        choices=VISIBILITY_CHOICES, 
        default='public',
        help_text="Who can see this post"
    )

    def get_absolute_url(self):
        return f"/feed/normal/post/{self.id}/"
    
    def get_image_url(self):
        """Get image URL from Cloudinary or local storage."""
        if self.cloudinary_image:
            return self.cloudinary_image.secure_url
        elif self.image:
            return self.image.url
        return None
    
    def has_image(self):
        """Check if post has an image from either source."""
        return bool(self.cloudinary_image or self.image)

    def total_likes(self):
        return self.likes.count()
    
    def total_bookmarks(self):
        return self.bookmarked_by.count()
    
    def reaction_summary(self):
        """Get reaction counts grouped by type"""
        reactions = self.reactions.values('reaction_type').annotate(
            count=models.Count('id')
        ).order_by('-count')
        return {r['reaction_type']: r['count'] for r in reactions}
    
    def total_reactions(self):
        return self.reactions.count()

    def __str__(self):
        return f"{self.author.username}: {self.content[:30]}..."

    class Meta:
        ordering = ['-created_at']
        indexes = [
            # Primary feed queries (Layered Feed Algorithm)
            models.Index(fields=['-created_at']),  # Fresh layer
            models.Index(fields=['-last_interaction']),  # Active layer
            models.Index(fields=['-engagement_score', '-created_at']),  # Evergreen layer
            # Author posts query
            models.Index(fields=['author', '-created_at']),
        ]


class Reaction(models.Model):
    """Multiple reaction types instead of just like"""
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True)
    REACTION_TYPES = [
        ('like', 'Like'),
        ('love', 'Love'),
        ('haha', 'Haha'),
        ('wow', 'Wow'),
        ('sad', 'Sad'),
        ('angry', 'Angry'),
    ]

    post = models.ForeignKey(NormalPost, on_delete=models.CASCADE, related_name='reactions')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    reaction_type = models.CharField(max_length=10, choices=REACTION_TYPES)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('post', 'user')  # One reaction per user per post
    
    def __str__(self):
        return f"{self.user.username} reacted {self.reaction_type} to post {self.post.id}"


class Comment(models.Model):
    uuid = models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True)

    post = models.ForeignKey(NormalPost, on_delete=models.CASCADE, related_name='comments')

    author = models.ForeignKey(User, on_delete=models.CASCADE)

    text = models.TextField()

    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='replies')

    likes = models.ManyToManyField(User, related_name='liked_comments', blank=True)

    created_at = models.DateTimeField(auto_now_add=True)



    def total_likes(self):

        return self.likes.count()



    def __str__(self):

        return f"{self.author.username}: {self.text[:20]}"
