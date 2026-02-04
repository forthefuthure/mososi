from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import permissions
from django.db.models import Q
from django.contrib.auth.models import User
from interactions.models import Tag
from normal_feed.models import NormalPost
from business_feed.models import BusinessPost
from learn_feed.models import KnowledgePost
from accounts.serializers import ProfileSerializer, UserSerializer
from normal_feed.serializers import NormalPostSerializer
from business_feed.serializers import BusinessPostSerializer
from learn_feed.serializers import KnowledgePostSerializer

class DiscoveryAPIView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request):
        query = request.query_params.get('q', '').strip()
        if not query:
            return Response({"message": "No query provided"}, status=400)

        # 1. Users
        users = User.objects.filter(
            Q(username__icontains=query) | Q(first_name__icontains=query)
        ).exclude(id=request.user.id)[:5]
        
        # 2. Content
        social = NormalPost.objects.filter(content__icontains=query)[:5]
        business = BusinessPost.objects.filter(Q(title__icontains=query) | Q(description__icontains=query))[:5]
        learn = KnowledgePost.objects.filter(question__icontains=query)[:5]

        return Response({
            "users": UserSerializer(users, many=True).data,
            "social_posts": NormalPostSerializer(social, many=True, context={'request': request}).data,
            "business_posts": BusinessPostSerializer(business, many=True, context={'request': request}).data,
            "learn_posts": KnowledgePostSerializer(learn, many=True, context={'request': request}).data,
        })
