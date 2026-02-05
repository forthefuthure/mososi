# connection/urls.py
"""
Connection App URLs - Handles friend/link management only.
Chat functionality has been moved to the 'chat' app.
"""
from django.urls import path
from . import views

app_name = "connection"
urlpatterns = [
    # ===== LINK/FRIEND MANAGEMENT =====
    
    # Link actions (send/accept/cancel/unlink)
    path('link/send/<int:user_id>/', views.send_link, name='send_link'),
    path('link/accept/<int:user_id>/', views.accept_link, name='accept_link'),
    path('link/cancel/<int:user_id>/', views.cancel_link, name='cancel_link'),
    path('link/unlink/<int:user_id>/', views.unlink, name='unlink'),
    
    # Link list views
    path('links/', views.link_list_view, name='link_list'),
    path('links/requests/', views.link_requests_view, name='link_requests'),
    path('links/linked/', views.linked_users_view, name='linked_users'),
    
    # User search and discovery
    path('search/', views.search_users, name='search_users'),
    path('search/ajax/', views.ajax_search_users, name='ajax_search_users'),
    path('discover/', views.contact_discovery_view, name='contact-discovery'),
    
    # Connection request handling (alternative endpoints)
    path('send-link/', views.send_link_request, name='send_link_request'),
    path('send/<str:username>/', views.send_request, name='send-request'),
    path('respond/<str:username>/<str:action>/', views.respond_to_request, name='respond-request'),
    
    # Connection list views
    path('', views.connections_view, name='connections'),
    path('pending/', views.pending_requests_view, name='pending-requests'),
    
    # ===== DEPRECATED - Redirects to Chat App =====
    # These are kept for backwards compatibility but redirect to the new chat app
]
