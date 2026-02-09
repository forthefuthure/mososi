from django.urls import path
from . import views

app_name = 'search_app'
urlpatterns = [
    path('', views.discovery_view, name='explore'),
    path('instant/', views.instant_search, name='instant_search'),
    path('suggestions/', views.search_suggestions, name='suggestions'),
    path('clear-history/', views.clear_search_history, name='clear_history'),
    path('remove-search/<uuid:search_uuid>/', views.remove_search_item, name='remove_search'),
]
