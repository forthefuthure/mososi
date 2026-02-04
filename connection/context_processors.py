from .models import Link

def pending_requests_count(request):
    if request.user.is_authenticated:
        count = Link.objects.filter(receiver=request.user, status='pending').count()
        return {'pending_count': count}
    return {'pending_count': 0}
