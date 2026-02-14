from django import template

register = template.Library()


@register.filter
def has_verification(user):
    """Check if user has any verification badge"""
    try:
        if hasattr(user, 'profile'):
            return user.profile.is_verified()
    except Exception:
        pass
    return False


@register.filter
def verification_badges(user):
    """Get user's verification badges"""
    try:
        if hasattr(user, 'profile'):
            return user.profile.get_verification_badges()
    except Exception:
        pass
    return []
