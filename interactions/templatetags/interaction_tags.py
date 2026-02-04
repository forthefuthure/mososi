import re
from django import template
from django.utils.safestring import mark_safe
from django.urls import reverse
from django.contrib.auth.models import User

register = template.Library()

@register.filter(name='urlize_interactions')
def urlize_interactions(value):
    """
    Converts @mentions and #hashtags into clickable links.
    Only links @mentions if the user actually exists.
    Hashtags link to the hashtag discovery page.
    """
    if not value:
        return value

    # 1. Process Mentions (@username)
    # Find all potential mentions first to batch query DB
    mention_pattern = r'@(\w+)'
    potential_usernames = set(re.findall(mention_pattern, value))
    
    if potential_usernames:
        # Fetch only existing users
        valid_usernames = set(
            User.objects.filter(username__in=potential_usernames)
            .values_list('username', flat=True)
        )

        def replace_mention(match):
            username = match.group(1)
            if username in valid_usernames:
                url = reverse('accounts:profile-view', args=[username])
                return f'<a href="{url}" class="mention-link">@{username}</a>'
            return match.group(0) # Return original text if user doesn't exist

        value = re.sub(mention_pattern, replace_mention, value)

    # 2. Process Hashtags (#hashtag)
    # Tags link to the hashtag discovery page
    def replace_tag(match):
        tag_name = match.group(1)
        url = reverse('interactions:hashtag', args=[tag_name.lower()])
        return f'<a href="{url}" class="hashtag-link">#{tag_name}</a>'

    value = re.sub(r'#(\w+)', replace_tag, value)

    return mark_safe(value)


@register.simple_tag
def trending_hashtags(limit=5):
    """
    Returns a list of trending hashtags for use in templates.
    Usage: {% trending_hashtags 5 as tags %}
    """
    from interactions.models import Tag
    return Tag.objects.order_by('-usage_count')[:limit]
