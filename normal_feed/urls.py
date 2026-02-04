from django.urls import path
from . import views

app_name = 'normal_feed'
urlpatterns = [
    path('', views.feed_view, name='feed'),
    path('post/<int:post_id>/', views.post_detail_view, name='post_detail'),
    path('create/', views.create_post_view, name='create_post'),
    path('edit/<int:post_id>/', views.edit_post, name='edit_post'),
    path('delete/<int:post_id>/', views.delete_post, name='delete_post'),
    path('like/<int:post_id>/', views.toggle_like, name='toggle_like'),
    path('comment/<int:post_id>/', views.add_comment, name='add_comment'),
    path('comment/delete/<int:comment_id>/', views.delete_comment, name='delete_comment'),
    path('comment/like/<int:comment_id>/', views.toggle_comment_like, name='toggle_comment_like'),
    path('share/<int:post_id>/', views.share_post, name='share-post'),
    # New routes
    path('react/<int:post_id>/', views.toggle_reaction, name='toggle_reaction'),
    path('bookmark/<int:post_id>/', views.toggle_bookmark, name='toggle_bookmark'),
    path('bookmarks/', views.bookmarked_posts_view, name='bookmarked_posts'),
]
