from django.urls import path
from . import views

app_name = 'normal_feed'
urlpatterns = [
    path('', views.feed_view, name='feed'),
    path('post/<uuid:post_uuid>/', views.post_detail_view, name='post_detail'),
    path('create/', views.create_post_view, name='create_post'),
    path('edit/<uuid:post_uuid>/', views.edit_post, name='edit_post'),
    path('delete/<uuid:post_uuid>/', views.delete_post, name='delete_post'),
    path('like/<uuid:post_uuid>/', views.toggle_like, name='toggle_like'),
    path('comment/<uuid:post_uuid>/', views.add_comment, name='add_comment'),
    path('comment/delete/<uuid:comment_uuid>/', views.delete_comment, name='delete_comment'),
    path('comment/like/<uuid:comment_uuid>/', views.toggle_comment_like, name='toggle_comment_like'),
    path('share/<uuid:post_uuid>/', views.share_post, name='share-post'),
    # New routes
    path('react/<uuid:post_uuid>/', views.toggle_reaction, name='toggle_reaction'),
    path('bookmark/<uuid:post_uuid>/', views.toggle_bookmark, name='toggle_bookmark'),
    path('bookmarks/', views.bookmarked_posts_view, name='bookmarked_posts'),
]
