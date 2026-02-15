from django.urls import path
from . import views

app_name = 'feature'

urlpatterns = [
    # Auth
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    
    # Feed
    path('', views.feed_view, name='feed'),
    path('page/<int:page>/', views.feed_view, name='feed_page'),
    path('post/<uuid:post_uuid>/', views.post_detail_view, name='post_detail'),
    path('create/', views.create_post_view, name='create_post'),
    
    # Chat
    path('chats/', views.chat_list_view, name='chat_list'),
    path('chat/<str:username>/', views.chat_room_view, name='chat_room'),
    path('chat/<str:username>/send/', views.send_message_view, name='send_message'),
    
    # Profile
    path('profile/', views.my_profile_view, name='my_profile'),
    path('profile/<str:username>/', views.profile_view, name='profile'),
    
    # Settings
    path('settings/refresh/', views.toggle_refresh_view, name='toggle_refresh'),
]
