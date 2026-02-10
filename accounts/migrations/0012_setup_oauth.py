# Generated manually for OAuth setup

from django.db import migrations
from django.conf import settings
import os


def create_oauth_apps(apps, schema_editor):
    """Create SocialApp records for Google and GitHub OAuth."""
    SocialApp = apps.get_model('socialaccount', 'SocialApp')
    Site = apps.get_model('sites', 'Site')
    
    # Get or create site
    site, _ = Site.objects.get_or_create(
        pk=1,
        defaults={
            'domain': 'mososi.up.railway.app',
            'name': 'Mososi'
        }
    )
    
    # Create Google OAuth app
    google_client_id = os.environ.get('GOOGLE_CLIENT_ID', '')
    google_secret = os.environ.get('GOOGLE_CLIENT_SECRET', '')
    
    if google_client_id:
        google_app, _ = SocialApp.objects.get_or_create(
            provider='google',
            defaults={
                'name': 'Google',
                'client_id': google_client_id,
                'secret': google_secret,
                'key': ''
            }
        )
        google_app.sites.add(site)
    
    # Create GitHub OAuth app
    github_client_id = os.environ.get('GITHUB_CLIENT_ID', '')
    github_secret = os.environ.get('GITHUB_CLIENT_SECRET', '')
    
    if github_client_id:
        github_app, _ = SocialApp.objects.get_or_create(
            provider='github',
            defaults={
                'name': 'GitHub',
                'client_id': github_client_id,
                'secret': github_secret,
                'key': ''
            }
        )
        github_app.sites.add(site)


def remove_oauth_apps(apps, schema_editor):
    """Remove OAuth apps on rollback."""
    SocialApp = apps.get_model('socialaccount', 'SocialApp')
    SocialApp.objects.filter(provider__in=['google', 'github']).delete()


class Migration(migrations.Migration):
    dependencies = [
        ('accounts', '0011_add_uuid'),
        ('socialaccount', '0006_alter_socialaccount_extra_data'),
        ('sites', '0002_alter_domain_unique'),
    ]

    operations = [
        migrations.RunPython(create_oauth_apps, remove_oauth_apps),
    ]
