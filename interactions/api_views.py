from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import permissions, status
from rest_framework.pagination import PageNumberPagination
from .models import Tag
from django.db.models import Q

class StandardResultsSetPagination(PageNumberPagination):
    """Standard pagination for list views."""
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100

class HashtagSearchAPIView(APIView):
    """Search hashtags."""
    permission_classes = (permissions.IsAuthenticated,)
    
    def get(self, request):
        query = request.query_params.get('q', '').strip()
        if not query:
            return Response({
                'success': False,
                'message': 'No query provided'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Search tags by name
        tags = Tag.objects.filter(name__icontains=query).order_by('-usage_count')[:20]
        
        return Response({
            'success': True,
            'results': [
                {
                    'name': tag.name,
                    'usage_count': tag.usage_count
                }
                for tag in tags
            ]
        })

class TrendingHashtagsAPIView(APIView):
    """Get trending hashtags."""
    permission_classes = (permissions.IsAuthenticated,)
    
    def get(self, request):
        limit = int(request.query_params.get('limit', 10))
        tags = Tag.objects.order_by('-usage_count')[:limit]
        
        return Response({
            'success': True,
            'results': [
                {
                    'name': tag.name,
                    'usage_count': tag.usage_count
                }
                for tag in tags
            ]
        })
