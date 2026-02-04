from django.urls import path
from . import views

app_name = 'entertainment_feed'
urlpatterns = [
    path('', views.entertainment_feed_view, name='feed'),
    path('create/', views.create_media_post_view, name='create_post'),
    path('delete/<int:post_id>/', views.delete_post, name='delete_post'),
    path('comment/<int:post_id>/', views.add_media_comment, name='add_comment'),
    path('comment/delete/<int:comment_id>/', views.delete_media_comment, name='delete_comment'),
]
