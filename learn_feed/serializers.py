from rest_framework import serializers
from .models import KnowledgePost, Answer
from accounts.serializers import UserSerializer

class AnswerSerializer(serializers.ModelSerializer):
    author = UserSerializer(read_only=True)
    class Meta:
        model = Answer
        fields = ('id', 'author', 'content', 'is_correct', 'created_at')

class KnowledgePostSerializer(serializers.ModelSerializer):
    author = UserSerializer(read_only=True)
    answers = AnswerSerializer(many=True, read_only=True)
    upvotes = serializers.ReadOnlyField()
    is_upvoted = serializers.SerializerMethodField()

    class Meta:
        model = KnowledgePost
        fields = ('id', 'author', 'question', 'context_details', 'topic', 'is_solved', 'upvotes', 'is_upvoted', 'answers', 'created_at')

    def get_is_upvoted(self, obj):
        user = self.context.get('request').user
        if user.is_authenticated:
            return obj.upvoted_by.filter(id=user.id).exists()
        return False
