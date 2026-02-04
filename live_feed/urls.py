from django.urls import path
from . import views

app_name = 'live_feed'
urlpatterns = [
    # Channel routes
    path('channels/', views.channel_list_view, name='channel_list'),
    path('channels/create/', views.create_channel_view, name='create_channel'),
    path('channels/<int:channel_id>/', views.channel_dashboard_view, name='channel_dashboard'),
    path('channels/<int:channel_id>/follow/', views.follow_channel_view, name='follow_channel'),
    path('channels/<int:channel_id>/camera-operators/search/', views.search_users_for_camera, name='search_camera_operators'),
    path('channels/<int:channel_id>/camera-operators/add/', views.add_channel_camera_operator, name='add_channel_camera_operator'),
    path('channels/<int:channel_id>/camera-operators/remove/', views.remove_channel_camera_operator, name='remove_channel_camera_operator'),
    
    # Live session routes
    path('', views.live_feed_view, name='feed'),
    path('channels/<int:channel_id>/start/', views.create_live_session_view, name='create_session'),
    path('join/<int:session_id>/', views.join_session, name='join_session'),
    path('session/<int:session_id>/end/', views.end_session_view, name='end_session'),
    path('session/<int:session_id>/request-switch/', views.request_camera_switch, name='request_camera_switch'),
    
    # LiveKit API routes
    path('token/<int:session_id>/', views.get_livekit_token, name='get_token'),
    path('update-active-feed/<int:session_id>/', views.update_active_feed, name='update_active_feed'),
    
    # Camera operator management
    path('session/<int:session_id>/add-operator/', views.add_camera_operator_view, name='add_camera_operator'),
    path('session/<int:session_id>/remove-operator/', views.remove_camera_operator_view, name='remove_camera_operator'),
]

