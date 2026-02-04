import re
from django.contrib.auth.models import User
from django.contrib.contenttypes.models import ContentType
from .models import Tag, Mention

class InteractionService:
    @staticmethod
    def process_content(content, author, content_object):
        """
        Parses content for #tags and @mentions, creating records.
        """
        # 1. Process Mentions (@username)
        mention_pattern = r'@(\w+)'
        usernames = set(re.findall(mention_pattern, content))
        
        for username in usernames:
            try:
                receiver = User.objects.get(username=username)
                if receiver != author: # Don't mention self
                    Mention.objects.get_or_create(
                        sender=author,
                        receiver=receiver,
                        content_type=ContentType.objects.get_for_model(content_object),
                        object_id=content_object.id
                    )
                    # Future: Trigger Notification here
            except User.DoesNotExist:
                continue

        # 2. Process Tags (#tag)
        tag_pattern = r'#(\w+)'
        tag_names = set(re.findall(tag_pattern, content))
        
        for name in tag_names:
            tag, created = Tag.objects.get_or_create(name=name.lower())
            tag.usage_count += 1
            tag.save()
            # If the content object has a 'tags' field, add it here.
            # For now, we just track global usage.
