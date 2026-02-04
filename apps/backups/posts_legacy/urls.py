from django.urls import path
from . import views

app_name = "posts"
urlpatterns = [
    path("",views.list_posts_view,name ="list-posts-view"),
    path("create-post/",views.create_post_view,name ="create-post-view"),
    path("<str:post_id>/",views.post_display_view,name ="post-display-view"),
    path("delete/<str:post_id>/",views.delete_post_view,name ="delete-post-view"),
    path("edit/<str:post_id>/",views.edit_post_view,name ="edit-post-view"),
    path("edit/<str:post_id>/save/",views.edit_post_view_save,name ="edit-post-view-save"),
    path("<int:post_id>/like/", views.toggle_like_view, name="toggle-like-view"),
    
]
