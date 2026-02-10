from django.urls import path
from . import views

app_name = 'media_storage'

urlpatterns = [
    # Get upload signature for direct Cloudinary upload
    path('upload/signature/', views.get_upload_signature, name='upload_signature'),
    
    # Save metadata after successful upload
    path('upload/save/', views.save_upload_metadata, name='save_metadata'),
    
    # Delete media
    path('delete/<int:media_id>/', views.delete_media, name='delete_media'),
    
    # Get user's uploaded media
    path('my-media/', views.get_user_media, name='user_media'),
    
    # Get Cloudinary config for widget
    path('config/', views.get_cloudinary_config, name='config'),
    
    # Test Cloudinary connection (staff only)
    path('test-connection/', views.test_cloudinary_connection, name='test_connection'),
]
