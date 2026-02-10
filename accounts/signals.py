"""
Signals for accounts app.
Handles Profile creation for OAuth users.
"""
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from allauth.socialaccount.models import SocialAccount
from .models import Profile


@receiver(post_save, sender=User)
def create_profile_for_oauth_user(sender, instance, created, **kwargs):
    """
    Create Profile automatically when a new user is created via OAuth.
    This handles users created by django-allauth social authentication.
    """
    if created:
        # Check if this user has a social account (OAuth signup)
        has_social = SocialAccount.objects.filter(user=instance).exists()
        
        if has_social:
            # Create profile with defaults
            Profile.objects.get_or_create(
                user=instance,
                defaults={
                    'bios': '',
                    'country': '',
                    'location': '',
                }
            )


@receiver(post_save, sender=SocialAccount)
def create_profile_on_social_login(sender, instance, created, **kwargs):
    """
    Ensure Profile exists when social account is created.
    Backup signal in case the user signal doesn't fire.
    """
    if created:
        Profile.objects.get_or_create(
            user=instance.user,
            defaults={
                'bios': '',
                'country': '',
                'location': '',
            }
        )
