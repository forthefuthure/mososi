"""
Core Utility Functions
Shared utilities for efficient database operations across the application.
"""

import random
from django.db.models import QuerySet
from typing import List, Optional


def get_random_sample(queryset: QuerySet, limit: int, prefetch_fields: Optional[List[str]] = None) -> QuerySet:
    """
    Efficiently get random samples from a queryset WITHOUT using order_by('?').
    
    order_by('?') forces a full table scan which is O(n) and very slow for large tables.
    This approach is O(1) for getting IDs and O(limit) for the final query.
    
    Args:
        queryset: The base queryset to sample from
        limit: Maximum number of items to return
        prefetch_fields: Optional list of fields to select_related/prefetch_related
        
    Returns:
        QuerySet with random items
        
    Example:
        # Instead of: User.objects.exclude(...).order_by('?')[:5]
        # Use: get_random_sample(User.objects.exclude(...), 5, ['profile'])
    """
    # Get IDs only (very fast, doesn't load full objects)
    all_ids = list(queryset.values_list('id', flat=True)[:1000])  # Cap at 1000 for memory
    
    if not all_ids:
        return queryset.none()
    
    # Sample random IDs
    sample_size = min(len(all_ids), limit)
    random_ids = random.sample(all_ids, sample_size)
    
    # Build final queryset with only sampled IDs
    result = queryset.model.objects.filter(id__in=random_ids)
    
    # Apply prefetch/select_related if specified
    if prefetch_fields:
        for field in prefetch_fields:
            if '__' in field or field.endswith('_set'):
                result = result.prefetch_related(field)
            else:
                result = result.select_related(field)
    
    return result


def get_random_sample_weighted(queryset: QuerySet, limit: int, weight_field: str = None) -> QuerySet:
    """
    Get random samples with optional weighting (e.g., prioritize users with more mutual friends).
    
    Args:
        queryset: Base queryset
        limit: Maximum items to return
        weight_field: Field name to use for weighting (higher value = more likely to be selected)
        
    Returns:
        QuerySet with weighted random items
    """
    if weight_field:
        # Get items with weights
        items = list(queryset.values_list('id', weight_field)[:1000])
        if not items:
            return queryset.none()
        
        ids = [item[0] for item in items]
        weights = [max(item[1] or 0, 1) for item in items]  # Ensure minimum weight of 1
        
        # Weighted random selection
        sample_size = min(len(ids), limit)
        selected_ids = random.choices(ids, weights=weights, k=sample_size)
        
        # Remove duplicates while preserving some order
        seen = set()
        unique_ids = []
        for id in selected_ids:
            if id not in seen:
                seen.add(id)
                unique_ids.append(id)
        
        return queryset.model.objects.filter(id__in=unique_ids)
    else:
        return get_random_sample(queryset, limit)


def batch_get_mutual_friends_count(user, user_ids: List[int]) -> dict:
    """
    Efficiently get mutual friend counts for multiple users at once.
    
    Instead of N+1 queries (one per user), this does it in 2 queries.
    
    Args:
        user: The current user
        user_ids: List of user IDs to check mutual friends for
        
    Returns:
        Dict mapping user_id -> mutual_friends_count
    """
    from django.db.models import Q
    from connection.models import Link
    
    if not user_ids:
        return {}
    
    # Get current user's friend IDs (1 query)
    my_friend_ids = set(
        Link.objects.filter(
            Q(sender=user, status='accepted') | Q(receiver=user, status='accepted')
        ).values_list('sender_id', 'receiver_id').distinct()
    )
    
    # Flatten and remove self
    my_friends = set()
    for sender_id, receiver_id in my_friend_ids:
        if sender_id != user.id:
            my_friends.add(sender_id)
        if receiver_id != user.id:
            my_friends.add(receiver_id)
    
    # For each target user, get their friend IDs and count intersection
    result = {}
    
    # Get all friendships for target users (1 query)
    target_friendships = Link.objects.filter(
        Q(sender_id__in=user_ids) | Q(receiver_id__in=user_ids),
        status='accepted'
    ).values_list('sender_id', 'receiver_id')
    
    # Build friend sets for each target user
    target_friends = {uid: set() for uid in user_ids}
    for sender_id, receiver_id in target_friendships:
        if sender_id in target_friends:
            target_friends[sender_id].add(receiver_id)
        if receiver_id in target_friends:
            target_friends[receiver_id].add(sender_id)
    
    # Calculate mutual counts
    for uid in user_ids:
        result[uid] = len(my_friends & target_friends.get(uid, set()))
    
    return result
