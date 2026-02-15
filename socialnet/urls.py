"""
URL configuration for socialnet project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from accounts import views as accounts_views
from django.contrib.auth import views as auth_views
from django.urls import reverse_lazy 
from normal_feed import views as normal_feed_views
from django.contrib.sitemaps.views import sitemap
from django.views.generic import TemplateView
from .sitemaps import sitemaps

urlpatterns = [
    path('', normal_feed_views.feed_view, name='home'),
    
    # System URLs (MUST be before profile URLs)
    path('admin/', admin.site.urls),
    
    # SEO URLs
    path('robots.txt', TemplateView.as_view(template_name='robots.txt', content_type='text/plain')),
    path('sitemap.xml', sitemap, {'sitemaps': sitemaps}, name='django.contrib.sitemaps.views.sitemap'),
    
    # Health Check (DISABLED - uncomment if needed for monitoring)
    # path('health/', accounts_views.health_check, name='health-check'),
    
    # App URLs
    path('accounts/', include("accounts.urls")),
    path('accounts/', include('allauth.urls')),  # OAuth/Social auth
    path('connection/', include("connection.urls")),
    path('feed/normal/', include(('normal_feed.urls', 'normal_feed'), namespace='normal_feed')),
    path('feed/business/', include(('business_feed.urls', 'business_feed'), namespace='business_feed')),
    path('feed/learn/', include(('learn_feed.urls', 'learn_feed'), namespace='learn_feed')),
    # path('feed/entertainment/', include(('entertainment_feed.urls', 'entertainment_feed'), namespace='entertainment_feed')),  # DISABLED - saves Cloudinary quota
    path('feed/live/', include(('live_feed.urls', 'live_feed'), namespace='live_feed')),
    path('interactions/', include('interactions.urls')),
    path('notifications/', include('notifications.urls')),
    path('moderation/', include('moderation.urls')),
    path('explore/', include('search_app.urls')),
    
    # Chat App (messaging with attachments, audio, documents)
    path('chat/', include('chat.urls')),
    
    # Media Storage (Cloudinary direct upload)
    path('media/', include('media_storage.urls')),
    
    # Feature Phone Support (Basic Mode)
    path('feature/', include('feature.urls')),
    
    # MOBILE API
    path('api/v1/', include('socialnet.api_urls')),
    
    # Profile URLs at root level (SEO-friendly like Instagram/LinkedIn)
    # MUST be LAST to avoid catching system paths like /admin/, /health/, etc.
    path('<str:username>/', accounts_views.profile_view, name='profile-view'),
]


urlpatterns += [
   

    # PASSWORD RESET URLs
    path(
        'password-reset/',
        auth_views.PasswordResetView.as_view(
            template_name='accounts/password_reset.html'
        ),
        name='password_reset'
    ),
    path(
        'password-reset/done/',
        auth_views.PasswordResetDoneView.as_view(
            template_name='accounts/password_reset_done.html'
        ),
        name='password_reset_done'
    ),



    path(
        'reset/<uidb64>/<token>/',
        auth_views.PasswordResetConfirmView.as_view(
            template_name='accounts/password_reset_confirm.html',
            success_url=reverse_lazy('password_reset_complete')  # <-- must be set
        ),
        name='password_reset_confirm'
    ),
    path(
        'reset/done/',
        auth_views.PasswordResetCompleteView.as_view(
            template_name='accounts/password_reset_complete.html'
        ),
        name='password_reset_complete'
    ),
]

# Serve media files only in development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    # Serve static files manually for Daphne/ASGI dev server
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])

from django.conf.urls import handler404
from django.shortcuts import render

handler404 = "accounts.views.custom_404_view"


