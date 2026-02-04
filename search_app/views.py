from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.db.models import Q, Count
from django.contrib.auth.models import User
from django.views.decorators.http import require_POST

from .models import SearchLog
from .utils import RecommendationEngine
from interactions.models import Tag
from normal_feed.models import NormalPost
from business_feed.models import BusinessPost
from learn_feed.models import KnowledgePost


@login_required
def discovery_view(request):
    """Main Discovery Interface - Explore page."""
    query = request.GET.get('q', '').strip()
    category = request.GET.get('category', '')
    
    context = {
        'query': query,
        'category': category,
    }
    
    engine = RecommendationEngine(request.user)
    
    if query:
        # Log the search (avoid duplicates in short time)
        recent_same = SearchLog.objects.filter(
            user=request.user, 
            query=query
        ).order_by('-created_at').first()
        
        if not recent_same:
            SearchLog.objects.create(user=request.user, query=query)
        
        # Perform search
        context.update(perform_search(request.user, query))
        
    elif category == 'people':
        # People discovery mode
        suggested_people = engine.get_people_you_may_like(limit=20)
        context['suggested_people'] = suggested_people
        context['mode'] = 'people'
        
    elif category == 'foryou':
        # Personalized for you
        recommended_posts = engine.get_recommended_content(limit=15)
        trending_tags = Tag.objects.order_by('-usage_count')[:10]
        context.update({
            'recommended_posts': recommended_posts,
            'trending_tags': trending_tags,
            'mode': 'foryou',
        })
    else:
        # Default discovery view
        trending_tags = Tag.objects.order_by('-usage_count')[:10]
        suggested_people = engine.get_people_you_may_like(limit=6)
        recommended_posts = engine.get_recommended_content(limit=6)
        recent_searches = SearchLog.objects.filter(
            user=request.user
        ).order_by('-created_at').values('id', 'query').distinct()[:5]
        
        context.update({
            'trending_tags': trending_tags,
            'suggested_people': suggested_people,
            'recommended_posts': recommended_posts,
            'recent_searches': recent_searches,
        })
    
    return render(request, 'search_app/explore.html', context)


def perform_search(user, query):
    """Perform comprehensive search across all content types."""
    results = {}
    
    # 1. Search Users
    users = User.objects.filter(
        Q(username__icontains=query) | 
        Q(first_name__icontains=query) | 
        Q(last_name__icontains=query)
    ).exclude(id=user.id).select_related('profile')[:15]
    
    # 2. Search Tags
    clean_query = query.replace('#', '').replace('@', '')
    tags = Tag.objects.filter(
        name__icontains=clean_query
    ).order_by('-usage_count')[:10]
    
    # 3. Search Social Posts
    social_posts = NormalPost.objects.filter(
        content__icontains=query
    ).select_related('author', 'author__profile').order_by('-created_at')[:10]
    
    # 4. Search Business Posts
    biz_posts = BusinessPost.objects.filter(
        Q(title__icontains=query) | 
        Q(description__icontains=query)
    ).select_related('author', 'author__profile').order_by('-created_at')[:10]
    
    # 5. Search Learn/Q&A Posts
    learn_posts = KnowledgePost.objects.filter(
        Q(question__icontains=query) | 
        Q(topic__icontains=query) |
        Q(context_details__icontains=query)
    ).select_related('author', 'author__profile').order_by('-created_at')[:10]
    
    results = {
        'results_users': users,
        'results_tags': tags,
        'results_social': social_posts,
        'results_business': biz_posts,
        'results_learn': learn_posts,
        'has_results': any([users, tags, social_posts, biz_posts, learn_posts])
    }
    
    return results


@login_required
def instant_search(request):
    """
    AJAX endpoint for instant search preview.
    Returns quick results for live search dropdown.
    """
    query = request.GET.get('q', '').strip()
    
    if len(query) < 2:
        return JsonResponse({'results': {'users': [], 'tags': [], 'posts': []}})
    
    # Quick search - limited results for speed
    users = User.objects.filter(
        Q(username__icontains=query) | 
        Q(first_name__icontains=query)
    ).exclude(id=request.user.id).select_related('profile')[:4]
    
    users_data = [{
        'username': u.username,
        'name': u.get_full_name() or u.username,
        'avatar': u.profile.profile_picture.url if hasattr(u, 'profile') and u.profile.profile_picture else '/static/images/default-avatar.png'
    } for u in users]
    
    clean_query = query.replace('#', '')
    tags = Tag.objects.filter(name__icontains=clean_query).order_by('-usage_count')[:4]
    tags_data = [{'name': t.name, 'count': t.usage_count} for t in tags]
    
    posts = NormalPost.objects.filter(
        content__icontains=query
    ).select_related('author')[:3]
    posts_data = [{
        'id': p.id,
        'preview': p.content[:60] + '...' if len(p.content) > 60 else p.content,
        'author': p.author.username
    } for p in posts]
    
    return JsonResponse({
        'results': {
            'users': users_data,
            'tags': tags_data,
            'posts': posts_data,
        }
    })


@login_required
@require_POST
def clear_search_history(request):
    """Clear all search history for the user."""
    SearchLog.objects.filter(user=request.user).delete()
    return JsonResponse({'status': 'ok'})


@login_required
@require_POST
def remove_search_item(request, search_id):
    """Remove a single search history item."""
    SearchLog.objects.filter(id=search_id, user=request.user).delete()
    return JsonResponse({'status': 'ok'})


@login_required
def search_suggestions(request):
    """
    API endpoint for search suggestions based on:
    - User's search history
    - Popular searches
    - Trending tags
    """
    term = request.GET.get('term', '').strip()
    
    suggestions = []
    
    if term:
        # Match from search history
        history = SearchLog.objects.filter(
            user=request.user,
            query__icontains=term
        ).values_list('query', flat=True).distinct()[:3]
        suggestions.extend([{'type': 'history', 'text': h} for h in history])
        
        # Match from tags
        tags = Tag.objects.filter(
            name__icontains=term.replace('#', '')
        ).order_by('-usage_count')[:3]
        suggestions.extend([{'type': 'tag', 'text': f'#{t.name}'} for t in tags])
        
        # Match usernames
        users = User.objects.filter(
            username__icontains=term.replace('@', '')
        ).exclude(id=request.user.id)[:3]
        suggestions.extend([{'type': 'user', 'text': f'@{u.username}'} for u in users])
    else:
        # Return recent searches and trending
        history = SearchLog.objects.filter(
            user=request.user
        ).order_by('-created_at').values_list('query', flat=True).distinct()[:5]
        suggestions.extend([{'type': 'history', 'text': h} for h in history])
        
        trending = Tag.objects.order_by('-usage_count')[:5]
        suggestions.extend([{'type': 'trending', 'text': f'#{t.name}'} for t in trending])
    
    return JsonResponse({'suggestions': suggestions})
