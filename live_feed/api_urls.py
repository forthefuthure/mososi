from django.urls import path
from . import api_views

app_name = 'live_feed_api'
urlpatterns = [
    # Live Sessions
    path('', api_views.LiveSessionListAPIView.as_view(), name='list'),
    path('sessions/<int:pk>/', api_views.LiveSessionDetailAPIView.as_view(), name='session_detail'),
    path('sessions/<int:session_id>/end/', api_views.EndLiveSessionAPIView.as_view(), name='end_session'),
    path('sessions/<int:session_id>/token/', api_views.get_livekit_token, name='get_token'),
    path('sessions/<int:session_id>/switch-camera/', api_views.update_active_feed, name='switch_camera'),
    path('sessions/create/', api_views.CreateLiveSessionAPIView.as_view(), name='create_session'),
    
    # Channels
    path('channels/', api_views.ChannelListAPIView.as_view(), name='channel_list'),
    path('channels/<int:pk>/', api_views.ChannelDetailAPIView.as_view(), name='channel_detail'),
    path('channels/<int:channel_id>/follow/', api_views.FollowChannelAPIView.as_view(), name='follow_channel'),
    path('channels/<int:channel_id>/camera-operators/', api_views.ChannelCameraOperatorAPIView.as_view(), name='channel_camera_operators'),
    path('channels/<int:channel_id>/camera-operators/search/', api_views.SearchUsersForCameraAPIView.as_view(), name='search_camera_operators'),
]
