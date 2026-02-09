from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from .models import MediaPost, MediaComment
from interactions.services import InteractionService
from notifications.services import NotificationService
import mimetypes

def entertainment_feed_view(request):
    """Entertainment feed - PUBLIC ACCESS"""
    mode = request.GET.get('mode', 'all')
    # Filter for videos only, optimized with prefetch
    queryset = MediaPost.objects.filter(media_type='video').select_related('author__profile').prefetch_related('comments__author__profile', 'likes')
    
    if mode == 'trending':
        posts = queryset.filter(is_trending=True).order_by('-views_count')
    else:
        posts = queryset.order_by('-created_at')
        
    return render(request, 'entertainment_feed/feed.html', {'posts': posts})

@login_required
def delete_post(request, post_id):
    post = get_object_or_404(MediaPost, id=post_id)
    if request.user == post.author:
        post.delete()
        messages.success(request, "Clip deleted.")
    return redirect('entertainment_feed:feed')

@login_required
def create_media_post_view(request):
    if request.method == 'POST':
        caption = request.POST.get('caption', '')
        media_file = request.FILES.get('media_file')
        category = request.POST.get('category', 'General')
        
        if media_file:
            # Auto-detect type
            mime_type, _ = mimetypes.guess_type(media_file.name)
            media_type = 'video' if mime_type and mime_type.startswith('video') else 'image'
            
            post = MediaPost.objects.create(
                author=request.user,
                caption=caption,
                media_file=media_file,
                media_type=media_type,
                category=category
            )
            
            # Process interactions in caption
            InteractionService.process_content(caption, request.user, post)
            
            messages.success(request, "Clip uploaded successfully!")
        else:
            messages.warning(request, "Please upload a video clip.")
            
    return redirect('entertainment_feed:feed')

@login_required
def delete_media_comment(request, comment_id):
    comment = get_object_or_404(MediaComment, id=comment_id)
    if request.user == comment.author or request.user == comment.post.author:
        comment.delete()
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({'status': 'deleted'})
    return redirect('entertainment_feed:feed')

@login_required
def add_media_comment(request, post_id):
    if request.method == 'POST':
        post = get_object_or_404(MediaPost, id=post_id)
        text = request.POST.get('text', '').strip()
        if text:
            comment = MediaComment.objects.create(post=post, author=request.user, text=text)
            
            # Notification
            NotificationService.create_notification(request.user, post.author, 'comment', post)
            
            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({
                    'status': 'ok',
                    'user': request.user.username,
                    'text': text,
                    'avatar': request.user.profile.profile_picture.url if hasattr(request.user, 'profile') else '/static/images/default-avatar.png'
                })
    return redirect('entertainment_feed:feed')