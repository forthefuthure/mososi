# connection/urls.py
"""
Connection App URLs - Handles following system (like X/Twitter).
"""
from django.urls import path
from . import views

app_name = "connection"
urlpatterns = [
    # ===== FOLLOW SYSTEM (X-style) =====
    
    # Follow actions
    path('follow/<int:user_id>/', views.follow_user, name='follow_user'),
    path('unfollow/<int:user_id>/', views.unfollow_user, name='unfollow_user'),
    
    # Follow lists
    path('following/', views.following_list, name='following_list'),
    path('followers/', views.followers_list, name='followers_list'),
    
    # Contact discovery (find people via phone numbers)
    path('discover/', views.contact_discovery_view, name='contact-discovery'),
]
