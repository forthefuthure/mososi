from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from django.shortcuts import get_object_or_404
from django.contrib.auth.models import User
from django.db.models import Q
from .models import Message, Link
from .serializers import MessageSerializer
from accounts.serializers import UserSerializer, PublicProfileSerializer


class StandardResultsSetPagination(PageNumberPagination):
    """Standard pagination for list views."""
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100

class ChatListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = MessageSerializer
    permission_classes = (permissions.IsAuthenticated,)
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        username = self.kwargs['username']
        partner = get_object_or_404(User, username=username)
        # Filter out hidden messages for current user
        user = self.request.user
        queryset = Message.objects.filter(
            (Q(sender=user, receiver=partner) | 
             Q(sender=partner, receiver=user))
        ).exclude(
            Q(sender=user, is_hidden_sender=True) |
            Q(receiver=user, is_hidden_receiver=True)
        ).order_by('-created_at')
        return queryset

    def perform_create(self, serializer):
        username = self.kwargs['username']
        partner = get_object_or_404(User, username=username)
        serializer.save(sender=self.request.user, receiver=partner)
    
    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context
    
    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        return Response({
            'success': True,
            'data': response.data
        })
    
    def create(self, request, *args, **kwargs):
        response = super().create(request, *args, **kwargs)
        return Response({
            'success': True,
            'message': 'Message sent successfully.',
            'data': response.data
        }, status=status.HTTP_201_CREATED)

class ChatPartnersAPIView(generics.ListAPIView):
    """
    Returns a list of users the current user has chatted with.
    """
    serializer_class = PublicProfileSerializer
    permission_classes = (permissions.IsAuthenticated,)
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        user = self.request.user
        # Get users from messages (distinct partners)
        message_partners = Message.objects.filter(
            Q(sender=user) | Q(receiver=user)
        ).exclude(
            Q(sender=user, is_hidden_sender=True) |
            Q(receiver=user, is_hidden_receiver=True)
        ).values_list('sender', 'receiver')
        
        partner_ids = set()
        for sender_id, receiver_id in message_partners:
            if sender_id == user.id:
                partner_ids.add(receiver_id)
            else:
                partner_ids.add(sender_id)
        
        # Also include accepted connections
        links = Link.objects.filter(
            (Q(sender=user) | Q(receiver=user)),
            status='accepted'
        )
        for link in links:
            if link.sender == user:
                partner_ids.add(link.receiver.id)
            else:
                partner_ids.add(link.sender.id)
        
        from accounts.models import Profile
        return Profile.objects.filter(user_id__in=partner_ids).distinct()
    
    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context
    
    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        return Response({
            'success': True,
            'data': response.data
        })
