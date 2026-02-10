from rest_framework import serializers
from .models import NormalPost, Comment
from accounts.serializers import UserSerializer

class CommentSerializer(serializers.ModelSerializer):
    author = UserSerializer(read_only=True)
    class Meta:
        model = Comment
        fields = ('id', 'author', 'text', 'created_at', 'parent')

class NormalPostSerializer(serializers.ModelSerializer):
    author = UserSerializer(read_only=True)
    total_likes = serializers.ReadOnlyField()
    comments = CommentSerializer(many=True, read_only=True)
    is_liked = serializers.SerializerMethodField()
    image_url = serializers.SerializerMethodField()
    has_image = serializers.SerializerMethodField()

    class Meta:
        model = NormalPost
        fields = (
            'id', 'uuid', 'author', 'content', 'image', 'cloudinary_image',
            'image_url', 'has_image', 'feeling', 'location', 'visibility',
            'created_at', 'total_likes', 'is_liked', 'comments'
        )

    def get_is_liked(self, obj):
        user = self.context.get('request').user
        if user.is_authenticated:
            return obj.likes.filter(id=user.id).exists()
        return False

    def get_image_url(self, obj):
        """Get image URL from Cloudinary or local storage."""
        return obj.get_image_url()

    def get_has_image(self, obj):
        """Check if post has an image."""
        return obj.has_image()
