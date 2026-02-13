from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from .models import NormalPost, Comment, Reaction
from django.http import JsonResponse
from django.contrib import messages
from django.db.models import Prefetch, Count, Q
from django.core.paginator import Paginator
from interactions.services import InteractionService
from notifications.services import NotificationService
from connection.models import Follow

def feed_view(request):
    """
    Public feed view - accessible to everyone (like X/Twitter).
    Shows public posts by default.
    """
    layer = request.GET.get('layer', 'fresh')
    filter_type = request.GET.get('filter', 'all')
    
    # Base queryset - only show public posts for non-authenticated users
    queryset = NormalPost.objects.select_related('author__profile').prefetch_related(
        Prefetch('comments', queryset=Comment.objects.select_related('author__profile').filter(parent__isnull=True).order_by('-created_at')),
        'likes',
        'reactions',
        'bookmarked_by'
    ).annotate(
        comment_count=Count('comments'),
        reaction_count=Count('reactions')
    )
    
    # Apply visibility filters
    if request.user.is_authenticated:
        # Authenticated users see:
        # - All public posts
        # - Followers-only posts from users they follow
        # - Their own posts regardless of visibility
        following_ids = Follow.objects.filter(
            follower=request.user
        ).values_list('following_id', flat=True)
        
        queryset = queryset.filter(
            Q(visibility='public') |
            Q(visibility='followers', author_id__in=following_ids) |
            Q(author=request.user)
        )
    else:
        # Non-authenticated users only see public posts
        queryset = queryset.filter(visibility='public')
    
    # Filter options
    if filter_type == 'following' and request.user.is_authenticated:
        # Get users the current user follows
        following_ids = Follow.objects.filter(
            follower=request.user
        ).values_list('following_id', flat=True)
        queryset = queryset.filter(author_id__in=following_ids)
    elif filter_type == 'popular':
        queryset = queryset.filter(engagement_score__gte=5)
    elif filter_type == 'media':
        queryset = queryset.exclude(image='').exclude(image__isnull=True)
    
    # Layer-based sorting
    if layer == 'active':
        posts = queryset.order_by('-last_interaction')
    elif layer == 'evergreen':
        posts = queryset.order_by('-engagement_score', '-created_at')
    elif layer == 'following' and request.user.is_authenticated:
        # Get posts only from people user follows
        following_ids = Follow.objects.filter(
            follower=request.user
        ).values_list('following_id', flat=True)
        posts = queryset.filter(author_id__in=following_ids).order_by('-created_at')
    else:  # fresh (default)
        posts = queryset.order_by('-created_at')
    
    # Pagination
    paginator = Paginator(posts, 10)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    # Check if this is an AJAX request for infinite scroll
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        from django.template.loader import render_to_string
        html = render_to_string('normal_feed/partials/posts_partial.html', {
            'posts': page_obj,
            'request': request,
            'user': request.user if request.user.is_authenticated else None,
        }, request=request)
        return JsonResponse({
            'html': html,
            'has_next': page_obj.has_next(),
            'next_page': page_obj.next_page_number() if page_obj.has_next() else None,
        })
    
    # Get suggested users (for "Who to follow" sidebar) - only for authenticated users
    suggested_users = []
    if request.user.is_authenticated:
        following_ids = list(Follow.objects.filter(
            follower=request.user
        ).values_list('following_id', flat=True))
        following_ids.append(request.user.id)
        
        # Efficient random sampling (replaces slow order_by('?'))
        from django.contrib.auth.models import User
        from socialnet.utils import get_random_sample
        base_queryset = User.objects.exclude(id__in=following_ids)
        suggested_users = get_random_sample(base_queryset, 5, ['profile'])

    return render(request, 'normal_feed/feed.html', {
        'posts': page_obj,
        'page_obj': page_obj,
        'active_layer': layer,
        'current_filter': filter_type,
        'suggested_users': suggested_users,
    })

def post_detail_view(request, post_uuid):
    """
    Public post detail view - accessible to everyone.
    Respects post visibility settings.
    """
    post = get_object_or_404(
        NormalPost.objects.select_related('author__profile').prefetch_related(
            Prefetch('comments', queryset=Comment.objects.select_related('author__profile').order_by('-created_at')),
            'likes',
            'reactions'
        ),
        uuid=post_uuid
    )
    
    # Check visibility permissions
    can_view = False
    if post.visibility == 'public':
        can_view = True
    elif request.user.is_authenticated:
        if post.author == request.user:
            can_view = True
        elif post.visibility == 'followers':
            # Check if user follows the author
            can_view = Follow.objects.filter(follower=request.user, following=post.author).exists()
    
    if not can_view:
        messages.error(request, "You don't have permission to view this post.")
        return redirect('normal_feed:feed')
    
    # Get user's reaction if authenticated
    user_reaction = None
    if request.user.is_authenticated:
        user_reaction = post.reactions.filter(user=request.user).first()
    
    return render(request, 'normal_feed/post_detail.html', {
        'post': post,
        'user_reaction': user_reaction,
    })

@login_required
def create_post_view(request):
    if request.method == 'POST':
        content = request.POST.get('content', '').strip()
        image = request.FILES.get('image')
        feeling = request.POST.get('feeling', '')
        location = request.POST.get('location', '').strip()
        cloudinary_media_id = request.POST.get('cloudinary_media_id', '').strip()
        
        if content or image or cloudinary_media_id:
            # Get Cloudinary media if provided
            cloudinary_image = None
            if cloudinary_media_id:
                from media_storage.models import CloudinaryMedia
                try:
                    cloudinary_image = CloudinaryMedia.objects.get(
                        id=cloudinary_media_id,
                        uploaded_by=request.user
                    )
                except CloudinaryMedia.DoesNotExist:
                    pass
            
            # Server-side upload to Cloudinary if image provided but no cloudinary_image
            if image and not cloudinary_image:
                import cloudinary
                import cloudinary.uploader
                from media_storage.models import CloudinaryMedia
                
                try:
                    # Upload to Cloudinary
                    upload_result = cloudinary.uploader.upload(
                        image,
                        folder=f'posts/normal/{request.user.id}',
                        resource_type='auto'
                    )
                    
                    # Create CloudinaryMedia record
                    cloudinary_image = CloudinaryMedia.objects.create(
                        public_id=upload_result['public_id'],
                        secure_url=upload_result['secure_url'],
                        resource_type=upload_result.get('resource_type', 'image'),
                        format=upload_result.get('format', ''),
                        width=upload_result.get('width'),
                        height=upload_result.get('height'),
                        bytes=upload_result.get('bytes'),
                        folder=upload_result.get('folder', ''),
                        version=str(upload_result.get('version', '')),
                        uploaded_by=request.user,
                        purpose='post_image'
                    )
                except Exception as e:
                    logger.error(f"Failed to upload image to Cloudinary: {e}")
                    # Fallback to local storage if Cloudinary fails
                    pass
            
            post = NormalPost.objects.create(
                author=request.user,
                content=content,
                image=None,  # Don't store locally when using Cloudinary
                cloudinary_image=cloudinary_image,
                feeling=feeling,
                location=location
            )
            # Process Interactions
            InteractionService.process_content(content, request.user, post)
            
            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({
                    'status': 'ok',
                    'post_id': post.id,
                    'message': 'Post created successfully!'
                })
            
            messages.success(request, "Post created successfully!")
        else:
            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({'status': 'error', 'message': 'Post cannot be empty.'}, status=400)
            messages.warning(request, "Post cannot be empty.")
            
    return redirect('normal_feed:feed')

@login_required
def delete_post(request, post_uuid):
    post = get_object_or_404(NormalPost, uuid=post_uuid)
    if request.user == post.author:
        post.delete()
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({'status': 'deleted'})
        messages.success(request, "Post deleted.")
    return redirect('normal_feed:feed')

@login_required
def edit_post(request, post_uuid):
    post = get_object_or_404(NormalPost, uuid=post_uuid)
    if request.user != post.author:
        return redirect('normal_feed:feed')
        
    if request.method == 'POST':
        content = request.POST.get('content')
        feeling = request.POST.get('feeling', '')
        location = request.POST.get('location', '')
        
        if content:
            post.content = content
            post.feeling = feeling
            post.location = location
            post.save()
            
            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({'status': 'ok', 'message': 'Post updated.'})
            
            messages.success(request, "Post updated.")
            return redirect('normal_feed:feed')
            
    return render(request, 'normal_feed/edit_post.html', {'post': post})

@login_required
def add_comment(request, post_uuid):
    if request.method == 'POST':
        post = get_object_or_404(NormalPost, uuid=post_uuid)
        text = request.POST.get('text', '').strip()
        parent_uuid = request.POST.get('parent_id')
        
        if text:
            parent_comment = None
            if parent_uuid:
                parent_comment = get_object_or_404(Comment, uuid=parent_uuid)

            comment = Comment.objects.create(
                post=post, 
                author=request.user, 
                text=text,
                parent=parent_comment
            )
            
            # Process Interactions (Mentions/Tags)
            InteractionService.process_content(text, request.user, comment)
            
            # Trigger Notification for Post Author
            if not parent_comment:
                NotificationService.create_notification(request.user, post.author, 'comment', post)
            else:
                # Trigger Notification for Parent Comment Author (Reply)
                NotificationService.create_notification(request.user, parent_comment.author, 'reply', comment)
            
            post.engagement_score += 2
            post.save()
            
            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({
                    'status': 'ok',
                    'comment_id': comment.id,
                    'comments_count': post.comments.count(),
                    'user': request.user.username,
                    'full_name': request.user.get_full_name() or request.user.username,
                    'text': text,
                    'avatar': request.user.profile.get_profile_picture_url(),
                    'is_reply': bool(parent_comment),
                    'created_at': 'Just now'
                })
                
    return redirect('normal_feed:feed')

@login_required
def delete_comment(request, comment_uuid):
    comment = get_object_or_404(Comment, uuid=comment_uuid)
    
    if request.user == comment.author or request.user == comment.post.author:
        post = comment.post
        comment.delete()
        
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({
                'status': 'deleted',
                'comments_count': post.comments.count()
            })
        
        messages.success(request, "Comment deleted.")
    
    return redirect('normal_feed:feed')

@login_required
def toggle_comment_like(request, comment_uuid):
    comment = get_object_or_404(Comment, uuid=comment_uuid)
    
    if request.user in comment.likes.all():
        comment.likes.remove(request.user)
        liked = False
    else:
        comment.likes.add(request.user)
        liked = True
        NotificationService.create_notification(request.user, comment.author, 'like', comment)
    
    return JsonResponse({'liked': liked, 'total_likes': comment.total_likes()})

@login_required
def toggle_like(request, post_uuid):
    post = get_object_or_404(NormalPost, uuid=post_uuid)
    if request.user in post.likes.all():
        post.likes.remove(request.user)
        liked = False
    else:
        post.likes.add(request.user)
        liked = True
        post.engagement_score += 1
        post.save()
        
        NotificationService.create_notification(request.user, post.author, 'like', post)
    
    return JsonResponse({'liked': liked, 'total_likes': post.total_likes()})

@login_required
def toggle_reaction(request, post_uuid):
    """Add or change reaction on a post"""
    post = get_object_or_404(NormalPost, uuid=post_uuid)
    reaction_type = request.POST.get('reaction_type', 'like')
    
    existing_reaction = Reaction.objects.filter(post=post, user=request.user).first()
    
    if existing_reaction:
        if existing_reaction.reaction_type == reaction_type:
            # Remove reaction if clicking same one
            existing_reaction.delete()
            reacted = False
            current_reaction = None
        else:
            # Change reaction type
            existing_reaction.reaction_type = reaction_type
            existing_reaction.save()
            reacted = True
            current_reaction = reaction_type
    else:
        # Add new reaction
        Reaction.objects.create(post=post, user=request.user, reaction_type=reaction_type)
        reacted = True
        current_reaction = reaction_type
        post.engagement_score += 1
        post.save()
        
        NotificationService.create_notification(request.user, post.author, 'like', post)
    
    return JsonResponse({
        'reacted': reacted,
        'current_reaction': current_reaction,
        'total_reactions': post.total_reactions(),
        'reaction_summary': post.reaction_summary()
    })

@login_required
def toggle_bookmark(request, post_uuid):
    """Bookmark/unbookmark a post"""
    post = get_object_or_404(NormalPost, uuid=post_uuid)
    
    if request.user in post.bookmarked_by.all():
        post.bookmarked_by.remove(request.user)
        bookmarked = False
    else:
        post.bookmarked_by.add(request.user)
        bookmarked = True
    
    return JsonResponse({
        'bookmarked': bookmarked,
        'total_bookmarks': post.total_bookmarks()
    })

@login_required
def bookmarked_posts_view(request):
    """View saved/bookmarked posts"""
    posts = NormalPost.objects.filter(
        bookmarked_by=request.user
    ).select_related('author__profile').prefetch_related(
        'comments', 'likes', 'reactions'
    ).order_by('-created_at')
    
    # Pagination
    paginator = Paginator(posts, 10)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    # Check if this is an AJAX request for infinite scroll
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        from django.template.loader import render_to_string
        html = render_to_string('normal_feed/partials/posts_partial.html', {
            'posts': page_obj,
            'request': request,
            'user': request.user,
        }, request=request)
        return JsonResponse({
            'html': html,
            'has_next': page_obj.has_next(),
            'next_page': page_obj.next_page_number() if page_obj.has_next() else None,
        })
    
    return render(request, 'normal_feed/bookmarked.html', {
        'posts': page_obj,
        'page_obj': page_obj,
        'page_title': 'Saved Posts'
    })

@login_required
def share_post(request, post_uuid):
    post = get_object_or_404(NormalPost, uuid=post_uuid)
    
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({
            'status': 'ok',
            'share_url': request.build_absolute_uri(post.get_absolute_url()),
            'post_uuid': post.uuid
        })
    
    messages.success(request, f"You shared {post.author.username}'s post!")
    return redirect('normal_feed:feed')
