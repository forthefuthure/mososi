from django.contrib.sitemaps import Sitemap
from django.urls import reverse
from django.conf import settings
from normal_feed.models import NormalPost
from accounts.models import Profile
from django.contrib.auth.models import User


class StaticViewSitemap(Sitemap):
    """Sitemap for static pages."""
    priority = 0.8
    changefreq = 'daily'
    protocol = 'https'  # Force HTTPS
    
    def items(self):
        return ['home', 'normal_feed:feed', 'business_feed:feed', 'learn_feed:feed', 
                'live_feed:feed', 'search_app:explore']
    
    def location(self, item):
        return reverse(item)


class NormalPostSitemap(Sitemap):
    """Sitemap for public posts."""
    changefreq = 'hourly'
    priority = 0.9
    limit = 50000  # Maximum URLs per sitemap
    protocol = 'https'  # Force HTTPS
    
    def items(self):
        # Only include public posts
        return NormalPost.objects.filter(visibility='public').order_by('-created_at')
    
    def lastmod(self, item):
        return item.updated_at or item.created_at
    
    def location(self, item):
        return reverse('normal_feed:post_detail', kwargs={'post_uuid': item.uuid})


class ProfileSitemap(Sitemap):
    """Sitemap for user profiles."""
    changefreq = 'daily'
    priority = 0.7
    limit = 50000
    protocol = 'https'  # Force HTTPS
    
    def items(self):
        # Include all active users
        return User.objects.filter(is_active=True)
    
    def lastmod(self, item):
        try:
            return item.profile.updated_at
        except:
            return item.date_joined
    
    def location(self, item):
        # Profile URLs are at root level without @ prefix
        return reverse('profile-view', kwargs={'username': item.username})


# Sitemap configuration
sitemaps = {
    'static': StaticViewSitemap,
    'posts': NormalPostSitemap,
    'profiles': ProfileSitemap,
}
