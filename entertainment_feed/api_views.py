from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import MediaPost, MediaComment
from .serializers import MediaPostSerializer, MediaCommentSerializer
import random

class MediaFeedAPIView(generics.ListCreateAPIView):
    """
    Returns a 'For You' style mix of trending and new content.
    """
    serializer_class = MediaPostSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_queryset(self):
        # Algorithm: 
        # 1. Get Trending
        trending = list(MediaPost.objects.filter(is_trending=True).order_by('-views_count')[:10])
        # 2. Get Recent
        recent = list(MediaPost.objects.all().order_by('-created_at')[:20])
        
        # 3. Mix them (simple shuffle for now)
        combined = list(set(trending + recent))
        random.shuffle(combined)
        return combined

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)

class MediaCommentCreateAPIView(generics.CreateAPIView):
    serializer_class = MediaCommentSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def perform_create(self, serializer):
        post = MediaPost.objects.get(pk=self.kwargs['pk'])
        serializer.save(author=self.request.user, post=post)

class ToggleMediaLikeAPIView(generics.GenericAPIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request, pk):
        try:
            post = MediaPost.objects.get(pk=pk)
            if request.user in post.likes.all():
                post.likes.remove(request.user)
                liked = False
            else:
                post.likes.add(request.user)
                liked = True
            return Response({"liked": liked, "total_likes": post.total_likes()})
        except MediaPost.DoesNotExist:
            return Response(status=status.HTTP_404_NOT_FOUND)

class IncrementViewAPIView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request, pk):
        try:
            post = MediaPost.objects.get(pk=pk)
            post.views_count += 1
            post.save()
            return Response({"views": post.views_count})
        except MediaPost.DoesNotExist:
            return Response(status=status.HTTP_404_NOT_FOUND)
