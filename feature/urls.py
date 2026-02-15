from django.urls import path
from . import views

app_name = 'feature'

urlpatterns = [
    # Auth
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register_view, name='register'),

    # Feed
    path('', views.feed_view, name='feed'),
    path('page/<int:page>/', views.feed_view, name='feed_page'),
    path('post/<uuid:post_uuid>/', views.post_detail_view, name='post_detail'),
    path('create/', views.create_post_view, name='create_post'),
    path('post/<uuid:post_uuid>/edit/', views.edit_post_view, name='edit_post'),
    path('post/<uuid:post_uuid>/delete/', views.delete_post_view, name='delete_post'),
    path('post/<uuid:post_uuid>/like/', views.toggle_like_view, name='toggle_like'),
    path('post/<uuid:post_uuid>/comment/', views.add_comment_view, name='add_comment'),
    path('comment/<uuid:comment_uuid>/delete/', views.delete_comment_view, name='delete_comment'),

    # Business
    path('business/', views.business_feed_view, name='business_feed'),
    path('business/page/<int:page>/', views.business_feed_view, name='business_feed_page'),
    path('business/create/', views.create_business_post_view, name='create_business_post'),
    path('business/post/<uuid:post_uuid>/', views.business_post_detail_view, name='business_post_detail'),

    # Learn/Q&A
    path('learn/', views.learn_feed_view, name='learn_feed'),
    path('learn/page/<int:page>/', views.learn_feed_view, name='learn_feed_page'),
    path('learn/create/', views.create_question_view, name='create_question'),
    path('learn/question/<uuid:question_uuid>/', views.question_detail_view, name='question_detail'),
    path('learn/question/<uuid:question_uuid>/answer/', views.answer_question_view, name='answer_question'),

    # Chat
    path('chats/', views.chat_list_view, name='chat_list'),
    path('chat/<str:username>/', views.chat_room_view, name='chat_room'),
    path('chat/<str:username>/send/', views.send_message_view, name='send_message'),

    # Profile
    path('profile/', views.my_profile_view, name='my_profile'),
    path('profile/<str:username>/', views.profile_view, name='profile'),
    path('profile/edit/', views.edit_profile_view, name='edit_profile'),
    path('profile/<str:username>/followers/', views.followers_list_view, name='followers_list'),
    path('profile/<str:username>/following/', views.following_list_view, name='following_list'),
    path('profile/<str:username>/follow/', views.toggle_follow_view, name='toggle_follow'),

    # Search
    path('search/', views.search_view, name='search'),

    # Settings
    path('settings/', views.settings_view, name='settings'),
    path('settings/refresh/', views.toggle_refresh_view, name='toggle_refresh'),
]
