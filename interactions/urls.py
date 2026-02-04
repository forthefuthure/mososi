from django.urls import path
from . import views

app_name = 'interactions'
urlpatterns = [
    path('search/', views.search_interactions, name='search'),
    path('tag/<str:tag_name>/', views.hashtag_view, name='hashtag'),
    path('trending/', views.trending_view, name='trending'),
    path('api/trending/', views.trending_sidebar_api, name='trending_api'),
]
