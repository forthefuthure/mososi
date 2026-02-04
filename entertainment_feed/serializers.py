from rest_framework import serializers
from .models import MediaPost, MediaComment
from accounts.serializers import UserSerializer

class MediaCommentSerializer(serializers.ModelSerializer):
    author = UserSerializer(read_only=True)
    class Meta:
        model = MediaComment
        fields = ('id', 'author', 'text', 'created_at')

class MediaPostSerializer(serializers.ModelSerializer):
    author = UserSerializer(read_only=True)
    total_likes = serializers.ReadOnlyField()
    is_liked = serializers.SerializerMethodField()

    class Meta:
        model = MediaPost
        fields = ('id', 'author', 'caption', 'media_file', 'thumbnail', 'media_type', 
                  'duration', 'music_track', 'category', 
                  'total_likes', 'views_count', 'shares_count', 'is_liked', 'created_at')

    def get_is_liked(self, obj):
        user = self.context.get('request').user
        if user.is_authenticated:
            return obj.likes.filter(id=user.id).exists()
        return False
