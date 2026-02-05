from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.pagination import PageNumberPagination
from .models import MediaPost, MediaComment
from .serializers import MediaPostSerializer, MediaCommentSerializer
import random


class StandardResultsSetPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100

class MediaFeedAPIView(generics.ListCreateAPIView):
    """
    Returns a 'For You' style mix of trending and new content.
    """
    serializer_class = MediaPostSerializer
    permission_classes = (permissions.IsAuthenticated,)
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        # Get all posts ordered by creation date
        # Note: For proper pagination with randomization, 
        # consider using a seeded random order or removing shuffle
        return MediaPost.objects.all().order_by('-created_at')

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
