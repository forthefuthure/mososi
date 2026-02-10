"""
Chat URL Configuration
"""

from django.urls import path
from . import views

app_name = 'chat'

urlpatterns = [
    # Chat list (inbox)
    path('', views.chat_list_view, name='chat_list'),
    
    # Chat room with a specific user
    path('<str:username>/', views.chat_room_view, name='chat_room'),
    
    # API endpoints for message pagination
    path('<str:username>/messages/', views.load_older_messages, name='load_messages'),
    
    # File upload endpoints
    path('api/upload/', views.upload_attachment, name='upload_attachment'),
    path('api/cloudinary-signature/', views.get_cloudinary_signature, name='cloudinary_signature'),
    
    # Reactions
    path('api/reaction/<uuid:message_uuid>/', views.add_reaction, name='add_reaction'),
    path('api/reaction/<uuid:message_uuid>/remove/', views.remove_reaction, name='remove_reaction'),
    
    # Message management
    path('api/message/<uuid:message_uuid>/delete/', views.delete_message, name='delete_message'),
    
    # Delete entire chat conversation
    path('delete/<int:user_id>/', views.delete_chat, name='delete_chat'),
    
    # Message Requests
    path('requests/', views.message_requests_view, name='message_requests'),
    path('api/request/<str:username>/', views.send_message_request, name='send_message_request'),
    path('api/request/<uuid:request_uuid>/respond/', views.respond_message_request, name='respond_message_request'),
    path('api/permission/<str:username>/', views.check_message_permission, name='check_permission'),
]
