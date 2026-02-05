from django.db.models import Count, Q
from django.contrib.auth.models import User
from connection.models import Link
from interactions.models import Tag, Mention
from normal_feed.models import NormalPost
from search_app.models import SearchLog

class RecommendationEngine:
    def __init__(self, user):
        self.user = user

    def get_people_you_may_like(self, limit=5):
        """
        Recommends people based on:
        1. Mutual Friends (Friends of Friends)
        2. Shared Interests (based on Search History) - simplified for now
        """
        # Get my friends
        my_friends = Link.objects.filter(
            (Q(sender=self.user) | Q(receiver=self.user)),
            status='accepted'
        ).values_list('sender_id', 'receiver_id')
        
        my_friend_ids = set()
        for s, r in my_friends:
            my_friend_ids.add(s if s != self.user.id else r)

        # Find friends of friends who are NOT my friends
        # This is a heavy query, optimized for MVP
        candidates = Link.objects.filter(
            (Q(sender__in=my_friend_ids) | Q(receiver__in=my_friend_ids)),
            status='accepted'
        ).exclude(sender=self.user).exclude(receiver=self.user)

        candidate_ids = []
        for c in candidates:
            # If sender is my friend, receiver is the candidate, and vice versa
            uid = c.receiver.id if c.sender.id in my_friend_ids else c.sender.id
            if uid not in my_friend_ids:
                candidate_ids.append(uid)

        # Sort by frequency (most mutual friends)
        from collections import Counter
        counts = Counter(candidate_ids)
        top_ids = [uid for uid, _ in counts.most_common(limit)]
        
        # Fallback to random if no mutuals - use efficient sampling
        if not top_ids:
            from socialnet.utils import get_random_sample
            base_queryset = User.objects.exclude(id__in=list(my_friend_ids) + [self.user.id])
            return get_random_sample(base_queryset, limit, ['profile'])

        return User.objects.filter(id__in=top_ids)

    def get_recommended_content(self, limit=10):
        """
        Recommends posts based on:
        1. Tags used in recent searches.
        2. Posts liked by friends.
        """
        # 1. Get recent search terms (hashtags)
        recent_searches = SearchLog.objects.filter(user=self.user).order_by('-created_at')[:5].values_list('query', flat=True)
        search_tags = [q.replace('#', '') for q in recent_searches if q.startswith('#')]

        # 2. Get posts matching those tags
        # Since we don't have a direct M2M tag field on NormalPost yet (parsed via regex),
        # we do a text search for the tag. Ideally, we should add a Tag M2M to Post.
        # For now, we simulate "smart" by matching content.
        
        query = Q()
        if search_tags:
            for tag in search_tags:
                query |= Q(content__icontains=tag)
        
        if query:
            recommended = NormalPost.objects.filter(query).exclude(author=self.user).order_by('-created_at')[:limit]
            if recommended.exists():
                return recommended

        # Fallback: Posts with high engagement from yesterday
        return NormalPost.objects.all().order_by('-engagement_score', '-created_at')[:limit]
