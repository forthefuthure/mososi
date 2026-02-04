from rest_framework import serializers
from .models import LiveSession, Channel
from accounts.serializers import UserSerializer

class ChannelSerializer(serializers.ModelSerializer):
    owner = UserSerializer(read_only=True)
    follower_count = serializers.SerializerMethodField()
    is_followed = serializers.SerializerMethodField()
    is_owner = serializers.SerializerMethodField()
    active_session = serializers.SerializerMethodField()
    camera_operators = UserSerializer(many=True, read_only=True)
    
    class Meta:
        model = Channel
        fields = (
            'id', 'name', 'unique_number', 'description', 'owner',
            'follower_count', 'is_followed', 'is_owner', 'active_session',
            'camera_operators', 'created_at', 'updated_at'
        )
    
    def get_follower_count(self, obj):
        return obj.followers.count()
    
    def get_is_followed(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.is_followed_by(request.user)
        return False
    
    def get_is_owner(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.owner == request.user
        return False
    
    def get_active_session(self, obj):
        session = obj.get_active_session()
        if session:
            return LiveSessionSerializer(session, context=self.context).data
        return None


class LiveSessionSerializer(serializers.ModelSerializer):
    host = UserSerializer(read_only=True)
    channel = ChannelSerializer(read_only=True)
    director = UserSerializer(read_only=True)
    camera_operators = UserSerializer(many=True, read_only=True)
    camera_operator_ids = serializers.SerializerMethodField()
    is_director = serializers.SerializerMethodField()
    is_camera_operator = serializers.SerializerMethodField()
    is_host = serializers.SerializerMethodField()
    is_following = serializers.SerializerMethodField()
    livekit_room_name = serializers.CharField(read_only=True)
    
    class Meta:
        model = LiveSession
        fields = (
            'id', 'channel', 'host', 'title', 'is_active', 'camera_count',
            'active_camera', 'director', 'camera_operators', 'camera_operator_ids',
            'is_director', 'is_camera_operator', 'is_host', 'is_following',
            'livekit_room_name', 'created_at'
        )
    
    def get_camera_operator_ids(self, obj):
        ids = list(obj.camera_operators.values_list('id', flat=True))
        ids.append(obj.host.id)
        return ids
    
    def get_is_director(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return (obj.director == request.user) or (obj.channel.owner == request.user)
        return False
    
    def get_is_camera_operator(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return request.user in obj.camera_operators.all()
        return False
    
    def get_is_host(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.host == request.user
        return False
    
    def get_is_following(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.channel.is_followed_by(request.user)
        return False
