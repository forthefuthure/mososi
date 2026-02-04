from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.shortcuts import render, get_object_or_404
from django.core.paginator import Paginator
from django.db.models import Q, Count, F
from django.utils import timezone
from datetime import timedelta

from .models import Tag, Mention
from connection.models import Link
from normal_feed.models import NormalPost


@login_required
def search_interactions(request):
    """
    AJAX endpoint for auto-complete.
    Query: 'term'
    Type: 'mention' (@) or 'tag' (#)
    """
    term = request.GET.get('term', '').strip()
    type_ = request.GET.get('type', 'mention')
    
    results = []
    
    if type_ == 'mention':
        if term:
            # Search all users
            users = User.objects.filter(
                Q(username__icontains=term) | Q(first_name__icontains=term)
            ).exclude(id=request.user.id)[:5]
        else:
            # Return recent connections/friends if no term
            linked_users = Link.objects.filter(
                (Q(sender=request.user) | Q(receiver=request.user)),
                status='accepted'
            ).select_related('sender', 'receiver').order_by('-created_at')[:5]
            
            users = [l.receiver if l.sender == request.user else l.sender for l in linked_users]

        results = [{
            'id': u.username, 
            'text': u.get_full_name() or u.username, 
            'avatar': u.profile.profile_picture.url if hasattr(u, 'profile') and u.profile.profile_picture else '/static/images/default-avatar.png'
        } for u in users]
        
    elif type_ == 'tag':
        if term:
            tags = Tag.objects.filter(name__icontains=term).order_by('-usage_count')[:8]
        else:
            # Return popular tags if no term
            tags = Tag.objects.order_by('-usage_count')[:8]
        results = [{'id': t.name, 'text': f'#{t.name}', 'count': t.usage_count} for t in tags]
        
    return JsonResponse({'results': results})


@login_required
def hashtag_view(request, tag_name):
    """
    Display posts containing a specific hashtag.
    """
    # Get or create the tag
    tag, created = Tag.objects.get_or_create(
        name__iexact=tag_name,
        defaults={'name': tag_name.lower()}
    )
    
    # If the tag was just created, there are no posts
    if created:
        tag.name = tag_name.lower()
        tag.save()
    
    # Get sorting preference
    sort = request.GET.get('sort', 'recent')
    
    # Find posts containing this hashtag
    # Search for #tagname in content (case insensitive)
    posts = NormalPost.objects.filter(
        content__iregex=rf'#\b{tag.name}\b'
    ).select_related('author', 'author__profile')
    
    # Apply sorting
    if sort == 'popular':
        posts = posts.annotate(
            engagement=Count('likes') + Count('comments')
        ).order_by('-engagement', '-created_at')
    elif sort == 'top':
        posts = posts.annotate(
            engagement=Count('likes') + Count('comments')
        ).order_by('-engagement')
    else:  # recent
        posts = posts.order_by('-created_at')
    
    # Annotate with user-specific data
    for post in posts:
        post.is_liked = post.likes.filter(id=request.user.id).exists()
        post.is_bookmarked = post.bookmarked_by.filter(id=request.user.id).exists()
        post.total_likes = post.likes.count()
        post.total_comments = post.comments.count()
    
    # Paginate
    paginator = Paginator(posts, 10)
    page_obj = paginator.get_page(request.GET.get('page', 1))
    
    # Get related hashtags (tags that appear in the same posts)
    related_tags = Tag.objects.exclude(
        name=tag.name
    ).order_by('-usage_count')[:10]
    
    # Get trending hashtags for sidebar
    trending_tags = Tag.objects.order_by('-usage_count')[:5]
    
    context = {
        'tag': tag,
        'posts': page_obj,
        'page_obj': page_obj,
        'sort': sort,
        'related_tags': related_tags,
        'trending_tags': trending_tags,
    }
    
    return render(request, 'interactions/hashtag.html', context)


@login_required
def trending_view(request):
    """
    Display trending hashtags.
    """
    period = request.GET.get('period', 'week')
    
    # Calculate date range based on period
    now = timezone.now()
    if period == 'today':
        start_date = now - timedelta(days=1)
    elif period == 'week':
        start_date = now - timedelta(weeks=1)
    elif period == 'month':
        start_date = now - timedelta(days=30)
    else:  # all
        start_date = None
    
    # Get trending tags
    if start_date:
        # For time-based trending, we'd need to track usage over time
        # For now, just use usage_count as a proxy
        trending_tags = Tag.objects.filter(
            created_at__gte=start_date
        ).order_by('-usage_count')
        
        # If no recent tags, fall back to all-time popular
        if not trending_tags.exists():
            trending_tags = Tag.objects.order_by('-usage_count')
    else:
        trending_tags = Tag.objects.order_by('-usage_count')
    
    # Paginate
    paginator = Paginator(trending_tags, 20)
    page_obj = paginator.get_page(request.GET.get('page', 1))
    
    context = {
        'trending_tags': page_obj,
        'page_obj': page_obj,
        'period': period,
    }
    
    return render(request, 'interactions/trending.html', context)


@login_required
def trending_sidebar_api(request):
    """
    API endpoint to get trending hashtags for sidebar widgets.
    Returns JSON for AJAX loading.
    """
    limit = int(request.GET.get('limit', 5))
    trending_tags = Tag.objects.order_by('-usage_count')[:limit]
    
    data = [{
        'name': tag.name,
        'usage_count': tag.usage_count,
        'url': f'/interactions/tag/{tag.name}/'
    } for tag in trending_tags]
    
    return JsonResponse({'tags': data})
