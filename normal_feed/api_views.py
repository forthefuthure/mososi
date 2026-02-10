from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from rest_framework.views import APIView
from .models import NormalPost, Comment
from .serializers import NormalPostSerializer, CommentSerializer

class StandardResultsSetPagination(PageNumberPagination):
    """Standard pagination for list views."""
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100

class NormalPostListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = NormalPostSerializer
    permission_classes = (permissions.IsAuthenticated,)
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        # Get layer parameter (fresh, active, evergreen)
        layer = self.request.query_params.get('layer', 'fresh')
        
        queryset = NormalPost.objects.select_related('author__profile').prefetch_related(
            'comments__author__profile', 'comments__likes', 'likes'
        )
        
        # Apply layer filtering
        if layer == 'active':
            queryset = queryset.order_by('-last_interaction')
        elif layer == 'evergreen':
            queryset = queryset.order_by('-engagement_score')
        else:  # fresh (default)
            queryset = queryset.order_by('-created_at')
        
        return queryset

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context

    def perform_create(self, serializer):
        # Get Cloudinary media ID from request if provided
        cloudinary_media_id = self.request.data.get('cloudinary_media_id')
        cloudinary_image = None
        
        if cloudinary_media_id:
            from media_storage.models import CloudinaryMedia
            try:
                cloudinary_image = CloudinaryMedia.objects.get(
                    id=cloudinary_media_id,
                    uploaded_by=self.request.user
                )
            except CloudinaryMedia.DoesNotExist:
                pass
        
        post = serializer.save(
            author=self.request.user,
            cloudinary_image=cloudinary_image
        )
        
        # Link the media to this post
        if cloudinary_image:
            from django.contrib.contenttypes.models import ContentType
            cloudinary_image.content_type = ContentType.objects.get_for_model(post)
            cloudinary_image.object_id = post.id
            cloudinary_image.save()
        
        # Process interactions (mentions, hashtags)
        from interactions.services import InteractionService
        InteractionService.process_content(post.content, self.request.user, post)
        
        return post
    
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        post = self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        
        return Response({
            'success': True,
            'message': 'Post created successfully.',
            'data': serializer.data
        }, status=status.HTTP_201_CREATED, headers=headers)

class NormalPostDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    queryset = NormalPost.objects.select_related('author__profile').prefetch_related(
        'comments__author__profile', 'comments__likes', 'comments__replies', 'likes'
    )
    serializer_class = NormalPostSerializer
    permission_classes = (permissions.IsAuthenticated,)
    
    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context
    
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.author != request.user:
            return Response(
                {'success': False, 'message': 'You can only delete your own posts.'},
                status=status.HTTP_403_FORBIDDEN
            )
        self.perform_destroy(instance)
        return Response(
            {'success': True, 'message': 'Post deleted successfully.'},
            status=status.HTTP_200_OK
        )
    
    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        if instance.author != request.user:
            return Response(
                {'success': False, 'message': 'You can only edit your own posts.'},
                status=status.HTTP_403_FORBIDDEN
            )
        response = super().update(request, *args, **kwargs)
        return Response({
            'success': True,
            'message': 'Post updated successfully.',
            'data': response.data
        })

class ToggleLikeAPIView(generics.GenericAPIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request, pk):
        try:
            post = NormalPost.objects.get(pk=pk)
            if request.user in post.likes.all():
                post.likes.remove(request.user)
                liked = False
            else:
                post.likes.add(request.user)
                liked = True
                post.engagement_score += 1
                post.save()
                # Trigger notification
                from notifications.services import NotificationService
                NotificationService.create_notification(request.user, post.author, 'like', post)
            
            return Response({
                "liked": liked,
                "total_likes": post.total_likes()
            })
        except NormalPost.DoesNotExist:
            return Response(status=status.HTTP_404_NOT_FOUND)

class CommentListAPIView(generics.ListAPIView):
    """Get all comments for a post."""
    serializer_class = CommentSerializer
    permission_classes = (permissions.IsAuthenticated,)
    pagination_class = StandardResultsSetPagination
    
    def get_queryset(self):
        post_id = self.kwargs['post_id']
        return Comment.objects.filter(
            post_id=post_id,
            parent__isnull=True  # Only top-level comments
        ).select_related('author__profile').prefetch_related('replies__author__profile', 'likes').order_by('-created_at')
    
    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context

class CommentCreateAPIView(generics.CreateAPIView):
    serializer_class = CommentSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context

    def perform_create(self, serializer):
        post = NormalPost.objects.get(pk=self.kwargs['post_id'])
        parent_id = self.request.data.get('parent_id')
        parent = None
        if parent_id:
            try:
                parent = Comment.objects.get(pk=parent_id, post=post)
            except Comment.DoesNotExist:
                pass
        
        comment = serializer.save(author=self.request.user, post=post, parent=parent)
        
        # Process interactions (mentions, hashtags)
        from interactions.services import InteractionService
        InteractionService.process_content(comment.text, self.request.user, comment)
        
        # Update post engagement
        post.engagement_score += 2
        post.last_interaction = comment.created_at
        post.save()
        
        # Trigger notifications
        from notifications.services import NotificationService
        if not parent:
            NotificationService.create_notification(self.request.user, post.author, 'comment', post)
        else:
            NotificationService.create_notification(self.request.user, parent.author, 'reply', comment)
    
    def create(self, request, *args, **kwargs):
        response = super().create(request, *args, **kwargs)
        return Response({
            'success': True,
            'message': 'Comment added successfully.',
            'data': response.data
        }, status=status.HTTP_201_CREATED)

class CommentDeleteAPIView(generics.DestroyAPIView):
    """Delete a comment."""
    queryset = Comment.objects.all()
    permission_classes = (permissions.IsAuthenticated,)
    
    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        # Allow deletion if user is the comment author OR the post author
        if instance.author != request.user and instance.post.author != request.user:
            return Response(
                {'success': False, 'message': 'You can only delete your own comments.'},
                status=status.HTTP_403_FORBIDDEN
            )
        self.perform_destroy(instance)
        return Response(
            {'success': True, 'message': 'Comment deleted successfully.'},
            status=status.HTTP_200_OK
        )

class ToggleCommentLikeAPIView(generics.GenericAPIView):
    permission_classes = (permissions.IsAuthenticated,)

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context

    def post(self, request, comment_id):
        try:
            comment = Comment.objects.get(pk=comment_id)
            if request.user in comment.likes.all():
                comment.likes.remove(request.user)
                return Response({"liked": False, "total_likes": comment.total_likes()})
            else:
                comment.likes.add(request.user)
                # Trigger notification
                from notifications.services import NotificationService
                NotificationService.create_notification(request.user, comment.author, 'like', comment)
                return Response({"liked": True, "total_likes": comment.total_likes()})
        except Comment.DoesNotExist:
            return Response(status=status.HTTP_404_NOT_FOUND)

class SharePostAPIView(APIView):
    """Generate shareable URL for a post."""
    permission_classes = (permissions.IsAuthenticated,)
    
    def get(self, request, pk):
        try:
            post = NormalPost.objects.get(pk=pk)
            # Generate shareable URL
            share_url = request.build_absolute_uri(f'/feed/normal/#post-{post.id}')
            return Response({
                'success': True,
                'share_url': share_url,
                'post_id': post.id
            })
        except NormalPost.DoesNotExist:
            return Response(
                {'success': False, 'message': 'Post not found'},
                status=status.HTTP_404_NOT_FOUND
            )
