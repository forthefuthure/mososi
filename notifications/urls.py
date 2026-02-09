from django.urls import path
from . import views

urlpatterns = [
    path('', views.all_notifications_view, name='all_notifications'),
    path('mark-all-read/', views.mark_all_read, name='mark_all_read'),
    path('api/get/', views.get_notifications, name='get_notifications'),
    path('api/read/<uuid:notif_uuid>/', views.mark_read, name='mark_read'),
]
