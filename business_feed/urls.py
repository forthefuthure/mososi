from django.urls import path
from . import views

app_name = 'business_feed'
urlpatterns = [
    # Feed and posts
    path('', views.business_feed_view, name='feed'),
    path('create/', views.create_business_post_view, name='create_post'),
    path('post/<uuid:post_uuid>/', views.view_post, name='view_post'),
    path('edit/<uuid:post_uuid>/', views.edit_post, name='edit_post'),
    path('delete/<uuid:post_uuid>/', views.delete_post, name='delete_post'),
    path('post/<uuid:post_uuid>/views/', views.increment_post_views, name='increment_views'),
    
    # Save and collaborate
    path('save/<uuid:post_uuid>/', views.toggle_save_business_post, name='toggle_save'),
    path('collab/<uuid:post_uuid>/', views.request_collaboration, name='request_collaboration'),
    
    # Applications
    path('post/<uuid:post_uuid>/apply/', views.apply_to_opportunity, name='apply'),
    path('applications/', views.my_applications_view, name='my_applications'),
    path('post/<uuid:post_uuid>/applications/', views.manage_applications_view, name='manage_applications'),
    path('application/<uuid:application_uuid>/update/', views.update_application_status, name='update_application_status'),
    
    # Company profile
    path('company/', views.create_company_profile, name='company_profile'),
    
    # Saved searches
    path('search/save/', views.save_search, name='save_search'),
    path('search/<uuid:search_uuid>/delete/', views.delete_saved_search, name='delete_saved_search'),
    
    # Collaborations dashboard
    path('collaborations/', views.collaborations_dashboard_view, name='collaborations'),
]
