from rest_framework import serializers
from .models import Message, Link
from accounts.serializers import UserSerializer, PublicProfileSerializer


class MessageSerializer(serializers.ModelSerializer):
    """Message serializer with sender/receiver info."""
    sender = UserSerializer(read_only=True)
    receiver = UserSerializer(read_only=True)
    sender_profile = serializers.SerializerMethodField()
    receiver_profile = serializers.SerializerMethodField()
    
    class Meta:
        model = Message
        fields = (
            'id', 'sender', 'receiver', 'sender_profile', 'receiver_profile',
            'content', 'created_at', 'is_read'
        )
        read_only_fields = ('id', 'created_at', 'is_read')
    
    def get_sender_profile(self, obj):
        request = self.context.get('request')
        return PublicProfileSerializer(
            obj.sender.profile,
            context={'request': request}
        ).data if hasattr(obj.sender, 'profile') else None
    
    def get_receiver_profile(self, obj):
        request = self.context.get('request')
        return PublicProfileSerializer(
            obj.receiver.profile,
            context={'request': request}
        ).data if hasattr(obj.receiver, 'profile') else None


class LinkSerializer(serializers.ModelSerializer):
    """Connection link serializer."""
    sender = UserSerializer(read_only=True)
    receiver = UserSerializer(read_only=True)
    sender_profile = serializers.SerializerMethodField()
    receiver_profile = serializers.SerializerMethodField()
    
    class Meta:
        model = Link
        fields = (
            'id', 'sender', 'receiver', 'sender_profile', 'receiver_profile',
            'status', 'created_at'
        )
        read_only_fields = ('id', 'created_at')
    
    def get_sender_profile(self, obj):
        request = self.context.get('request')
        return PublicProfileSerializer(
            obj.sender.profile,
            context={'request': request}
        ).data if hasattr(obj.sender, 'profile') else None
    
    def get_receiver_profile(self, obj):
        request = self.context.get('request')
        return PublicProfileSerializer(
            obj.receiver.profile,
            context={'request': request}
        ).data if hasattr(obj.receiver, 'profile') else None
