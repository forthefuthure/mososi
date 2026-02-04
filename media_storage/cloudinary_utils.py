"""
Cloudinary Utilities for Direct Upload

This module provides:
1. Signature generation for signed uploads
2. URL building for transformations
3. Helper functions for different media types

Architecture:
- Client uploads directly to Cloudinary (no server load)
- Server generates signed upload parameters
- After upload, client sends metadata to save in database
"""

import time
import hashlib
import cloudinary
import cloudinary.uploader
from django.conf import settings


def configure_cloudinary():
    """Configure Cloudinary with settings from environment."""
    cloudinary.config(
        cloud_name=settings.CLOUDINARY_CLOUD_NAME,
        api_key=settings.CLOUDINARY_API_KEY,
        api_secret=settings.CLOUDINARY_API_SECRET,
        secure=True
    )


def generate_signature(params_to_sign: dict) -> dict:
    """
    Generate a signature for signed uploads.
    
    This allows clients to upload directly to Cloudinary
    without exposing the API secret.
    
    Args:
        params_to_sign: Dictionary of upload parameters
        
    Returns:
        Dictionary with signature, timestamp, api_key, and cloud_name
    """
    configure_cloudinary()
    
    timestamp = int(time.time())
    params_to_sign['timestamp'] = timestamp
    
    # Sort parameters and create string to sign
    sorted_params = sorted(params_to_sign.items())
    params_string = '&'.join([f"{k}={v}" for k, v in sorted_params if v])
    
    # Generate signature
    to_sign = params_string + settings.CLOUDINARY_API_SECRET
    signature = hashlib.sha1(to_sign.encode('utf-8')).hexdigest()
    
    return {
        'signature': signature,
        'timestamp': timestamp,
        'api_key': settings.CLOUDINARY_API_KEY,
        'cloud_name': settings.CLOUDINARY_CLOUD_NAME,
    }


def get_upload_params(
    folder: str = 'uploads',
    resource_type: str = 'image',
    tags: list = None,
    transformation: dict = None,
    allowed_formats: list = None,
    max_file_size: int = None,
    public_id: str = None,
) -> dict:
    """
    Generate upload parameters and signature for direct upload.
    
    Args:
        folder: Cloudinary folder to upload to
        resource_type: 'image', 'video', or 'raw'
        tags: List of tags to add to the upload
        transformation: Eager transformation to apply
        allowed_formats: List of allowed file extensions
        max_file_size: Maximum file size in bytes
        public_id: Custom public ID (optional)
        
    Returns:
        Complete upload parameters with signature
    """
    params = {
        'folder': folder,
    }
    
    if tags:
        params['tags'] = ','.join(tags)
    
    if transformation:
        params['eager'] = transformation
    
    if allowed_formats:
        params['allowed_formats'] = ','.join(allowed_formats)
    
    if public_id:
        params['public_id'] = public_id
    
    # Generate signature
    signature_data = generate_signature(params)
    
    return {
        **params,
        **signature_data,
        'resource_type': resource_type,
        'upload_url': f"https://api.cloudinary.com/v1_1/{settings.CLOUDINARY_CLOUD_NAME}/{resource_type}/upload",
    }


def get_profile_picture_params(user_id: int) -> dict:
    """Get upload params for profile pictures."""
    return get_upload_params(
        folder=f'profile_pictures/{user_id}',
        resource_type='image',
        tags=['profile', 'avatar'],
        transformation={'width': 500, 'height': 500, 'crop': 'fill', 'gravity': 'face'},
        allowed_formats=['jpg', 'jpeg', 'png', 'webp'],
        max_file_size=5 * 1024 * 1024,  # 5MB
    )


def get_cover_photo_params(user_id: int) -> dict:
    """Get upload params for cover photos."""
    return get_upload_params(
        folder=f'cover_photos/{user_id}',
        resource_type='image',
        tags=['cover', 'banner'],
        transformation={'width': 1500, 'height': 500, 'crop': 'fill'},
        allowed_formats=['jpg', 'jpeg', 'png', 'webp'],
        max_file_size=10 * 1024 * 1024,  # 10MB
    )


def get_post_media_params(user_id: int, feed_type: str = 'normal') -> dict:
    """Get upload params for post media (images/videos)."""
    return get_upload_params(
        folder=f'posts/{feed_type}/{user_id}',
        resource_type='auto',  # Auto-detect image or video
        tags=['post', feed_type],
        allowed_formats=['jpg', 'jpeg', 'png', 'webp', 'gif', 'mp4', 'mov', 'webm'],
        max_file_size=100 * 1024 * 1024,  # 100MB for videos
    )


def get_channel_thumbnail_params(channel_id: int) -> dict:
    """Get upload params for live channel thumbnails."""
    return get_upload_params(
        folder=f'channels/{channel_id}',
        resource_type='image',
        tags=['channel', 'thumbnail'],
        transformation={'width': 800, 'height': 450, 'crop': 'fill'},
        allowed_formats=['jpg', 'jpeg', 'png', 'webp'],
        max_file_size=5 * 1024 * 1024,  # 5MB
    )


def build_url(public_id: str, **transformations) -> str:
    """
    Build a Cloudinary URL with transformations.
    
    Args:
        public_id: The Cloudinary public ID
        **transformations: Width, height, crop, quality, format, etc.
        
    Returns:
        Transformed image URL
    """
    configure_cloudinary()
    
    return cloudinary.CloudinaryImage(public_id).build_url(**transformations)


def build_thumbnail_url(public_id: str, width: int = 300, height: int = 300) -> str:
    """Build a thumbnail URL."""
    return build_url(public_id, width=width, height=height, crop='fill', gravity='auto')


def build_responsive_url(public_id: str, width: int = 800) -> str:
    """Build a responsive image URL with auto format and quality."""
    return build_url(
        public_id,
        width=width,
        crop='scale',
        fetch_format='auto',
        quality='auto'
    )


def delete_asset(public_id: str, resource_type: str = 'image') -> dict:
    """Delete an asset from Cloudinary."""
    configure_cloudinary()
    return cloudinary.uploader.destroy(public_id, resource_type=resource_type)
