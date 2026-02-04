# connection/urls.py
from django.urls import path
from . import views

app_name = "connection"
urlpatterns = [
    path('link/send/<int:user_id>/', views.send_link, name='send_link'),
    path('link/accept/<int:user_id>/', views.accept_link, name='accept_link'),
    path('link/cancel/<int:user_id>/', views.cancel_link, name='cancel_link'),
    path('link/unlink/<int:user_id>/', views.unlink, name='unlink'),
    path('links/', views.link_list_view, name='link_list'),
    path('links/requests/', views.link_requests_view, name='link_requests'),
    path('links/linked/', views.linked_users_view, name='linked_users'),
    path('search/', views.search_users, name='search_users'),
    path('send-link/', views.send_link_request, name='send_link_request'),
    path('chat/<str:username>/', views.chat_view, name='chat'),
    path('send-message/', views.send_message, name='send_message'),
    path('messages/', views.messages_list_view, name='messages-list'),
    path('messages/delete/<int:user_id>/', views.delete_chat_view, name='delete_chat'),
    path('search/ajax/', views.ajax_search_users, name='ajax_search_users'),
    
    # New connection management endpoints
    path('', views.connections_view, name='connections'),
    path('pending/', views.pending_requests_view, name='pending-requests'),
    path('send/<str:username>/', views.send_request, name='send-request'),
    path('respond/<str:username>/<str:action>/', views.respond_to_request, name='respond-request'),
    path('discover/', views.contact_discovery_view, name='contact-discovery'),
]
