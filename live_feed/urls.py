from django.urls import path
from . import views

app_name = 'live_feed'
urlpatterns = [
    # Channel routes
    path('channels/', views.channel_list_view, name='channel_list'),
    path('channels/create/', views.create_channel_view, name='create_channel'),
    path('channels/<uuid:channel_uuid>/', views.channel_dashboard_view, name='channel_dashboard'),
    path('channels/<uuid:channel_uuid>/follow/', views.follow_channel_view, name='follow_channel'),
    path('channels/<uuid:channel_uuid>/camera-operators/search/', views.search_users_for_camera, name='search_camera_operators'),
    path('channels/<uuid:channel_uuid>/camera-operators/add/', views.add_channel_camera_operator, name='add_channel_camera_operator'),
    path('channels/<uuid:channel_uuid>/camera-operators/remove/', views.remove_channel_camera_operator, name='remove_channel_camera_operator'),
    
    # Live session routes
    path('', views.live_feed_view, name='feed'),
    path('channels/<uuid:channel_uuid>/start/', views.create_live_session_view, name='create_session'),
    path('join/<uuid:session_uuid>/', views.join_session, name='join_session'),
    path('session/<uuid:session_uuid>/end/', views.end_session_view, name='end_session'),
    path('session/<uuid:session_uuid>/request-switch/', views.request_camera_switch, name='request_camera_switch'),
    
    # LiveKit API routes
    path('token/<uuid:session_uuid>/', views.get_livekit_token, name='get_token'),
    path('update-active-feed/<uuid:session_uuid>/', views.update_active_feed, name='update_active_feed'),
    
    # Camera operator management
    path('session/<uuid:session_uuid>/add-operator/', views.add_camera_operator_view, name='add_camera_operator'),
    path('session/<uuid:session_uuid>/remove-operator/', views.remove_camera_operator_view, name='remove_camera_operator'),
]

