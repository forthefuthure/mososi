from django.urls import path
from . import api_views

app_name = 'notifications_api'
urlpatterns = [
    path('', api_views.NotificationListAPIView.as_view(), name='list'),
    path('unread-count/', api_views.NotificationUnreadCountAPIView.as_view(), name='unread_count'),
    path('mark-all-read/', api_views.MarkAllReadAPIView.as_view(), name='mark_all_read'),
    path('read/<int:pk>/', api_views.MarkSingleReadAPIView.as_view(), name='mark_single_read'),
]
