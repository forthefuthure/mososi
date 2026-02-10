from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.contrib.contenttypes.models import ContentType
from .models import Notification

class NotificationService:
    @staticmethod
    def create_notification(sender, recipient, type, target_object=None):
        if sender == recipient:
            return None

        # Create DB record
        notification = Notification.objects.create(
            sender=sender,
            recipient=recipient,
            notification_type=type,
            content_type=ContentType.objects.get_for_model(target_object) if target_object else None,
            object_id=target_object.id if target_object else None
        )

        # Get updated unread count
        unread_count = Notification.objects.filter(recipient=recipient, is_read=False).count()

        # Broadcast via Channels
        channel_layer = get_channel_layer()
        async_to_sync(channel_layer.group_send)(
            f"user_{recipient.id}",
            {
                "type": "general_notification", # New handler needed in consumer
                "id": notification.id,
                "sender": sender.username,
                "sender_avatar": sender.profile.profile_picture.url if hasattr(sender, 'profile') and sender.profile.profile_picture else '/static/images/default-avatar.png',
                "text": NotificationService.get_notification_text(type),
                "url": NotificationService.get_target_url(target_object, type),
                "timestamp": "Just now",
                "unread_count": unread_count
            }
        )
        return notification

    @staticmethod
    def get_notification_text(type):
        texts = {
            'mention': 'mentioned you in a post.',
            'like': 'liked your post.',
            'comment': 'commented on your post.',
            'reply': 'replied to your comment.',
            'collab': 'requested a collaboration.',
            'live': 'is live now!',
            'answer': 'answered your question.',
            'solved': 'marked your answer as correct.',
            'message_request': 'sent you a message request.'
        }
        return texts.get(type, 'sent a notification.')

    @staticmethod
    def get_target_url(obj, type):
        # Simplified URL resolution logic
        if not obj: return '#'
        
        try:
            if hasattr(obj, 'get_absolute_url'):
                return obj.get_absolute_url()
            
            # Manual fallback
            model_name = obj._meta.model_name
            if model_name == 'normalpost':
                return f'/feed/normal/#post-{obj.id}'
            elif model_name == 'businesspost':
                return f'/feed/business/#post-{obj.id}'
            elif model_name == 'knowledgepost':
                return f'/feed/learn/question/{obj.id}/'
            elif model_name == 'comment':
                # Link to the post the comment belongs to
                return f'/feed/normal/#post-{obj.post.id}'
            elif model_name == 'messagerequest':
                # Link to message requests page
                return '/chat/requests/'
        except:
            return '#'
        return '#'
