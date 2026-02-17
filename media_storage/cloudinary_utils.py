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
import logging
import cloudinary
import cloudinary.uploader
from django.conf import settings

logger = logging.getLogger(__name__)


def configure_cloudinary():
    """Configure Cloudinary with settings from environment."""
    try:
        cloudinary.config(
            cloud_name=settings.CLOUDINARY_CLOUD_NAME,
            api_key=settings.CLOUDINARY_API_KEY,
            api_secret=settings.CLOUDINARY_API_SECRET,
            secure=True
        )
        logger.info("Cloudinary configured successfully")
    except Exception as e:
        logger.error(f"Failed to configure Cloudinary: {e}")
        raise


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
    
    logger.debug(f"Generated signature for folder: {params_to_sign.get('folder', 'root')}")
    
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
    upload_preset: str = None,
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
        upload_preset: Cloudinary upload preset name (optional)
        
    Returns:
        Complete upload parameters with signature
    """
    params = {
        'folder': folder,
    }
    
    if upload_preset:
        params['upload_preset'] = upload_preset
    
    if tags:
        params['tags'] = ','.join(tags)
    
    if transformation:
        params['eager'] = transformation
    
    if allowed_formats:
        params['allowed_formats'] = ','.join(allowed_formats)
    
    if public_id:
        params['public_id'] = public_id
    
    # Build result
    result = {
        **params,
        'resource_type': resource_type,
        'cloud_name': settings.CLOUDINARY_CLOUD_NAME,
        'upload_url': f"https://api.cloudinary.com/v1_1/{settings.CLOUDINARY_CLOUD_NAME}/{resource_type}/upload",
    }
    
    # Only generate signature if NOT using upload preset (signed upload)
    # If using preset, it's an unsigned upload and doesn't need signature
    if not upload_preset:
        signature_data = generate_signature(params)
        result.update(signature_data)
        logger.info(f"Generated SIGNED upload params for folder: {folder}")
    else:
        logger.info(f"Generated UNSIGNED upload params with preset '{upload_preset}' for folder: {folder}")
    
    return result


def _get_preset(preset_type: str) -> str:
    """Get upload preset for a specific type from settings."""
    presets = getattr(settings, 'CLOUDINARY_UPLOAD_PRESETS', {})
    return presets.get(preset_type) or presets.get('default')


def get_profile_picture_params(user_id: int, upload_preset: str = None) -> dict:
    """Get upload params for profile pictures."""
    if upload_preset is None:
        upload_preset = _get_preset('profile')
    return get_upload_params(
        folder=f'profile_pictures/{user_id}',
        resource_type='image',
        tags=['profile', 'avatar'],
        transformation={'width': 500, 'height': 500, 'crop': 'fill', 'gravity': 'face'},
        allowed_formats=['jpg', 'jpeg', 'png', 'webp'],
        max_file_size=5 * 1024 * 1024,  # 5MB
        upload_preset=upload_preset,
    )


def get_cover_photo_params(user_id: int, upload_preset: str = None) -> dict:
    """Get upload params for cover photos."""
    if upload_preset is None:
        upload_preset = _get_preset('cover')
    return get_upload_params(
        folder=f'cover_photos/{user_id}',
        resource_type='image',
        tags=['cover', 'banner'],
        transformation={'width': 1500, 'height': 500, 'crop': 'fill'},
        allowed_formats=['jpg', 'jpeg', 'png', 'webp'],
        max_file_size=10 * 1024 * 1024,  # 10MB
        upload_preset=upload_preset,
    )


def get_post_media_params(user_id: int, feed_type: str = 'normal', upload_preset: str = None) -> dict:
    """Get upload params for post media (images/videos)."""
    if upload_preset is None:
        upload_preset = _get_preset('posts')
    return get_upload_params(
        folder=f'posts/{feed_type}/{user_id}',
        resource_type='auto',  # Auto-detect image or video
        tags=['post', feed_type],
        allowed_formats=['jpg', 'jpeg', 'png', 'webp', 'gif', 'mp4', 'mov', 'webm'],
        max_file_size=100 * 1024 * 1024,  # 100MB for videos
        upload_preset=upload_preset,
    )


def get_chat_attachment_params(user_id: int, attachment_type: str = 'document', upload_preset: str = None) -> dict:
    """Get upload params for chat attachments (images, audio, documents)."""
    if upload_preset is None:
        upload_preset = _get_preset('chat')
    
    # Different settings based on attachment type
    if attachment_type == 'image':
        allowed_formats = ['jpg', 'jpeg', 'png', 'webp', 'gif']
        max_size = 10 * 1024 * 1024  # 10MB
        transformation = {'width': 1920, 'height': 1920, 'crop': 'limit'}
    elif attachment_type == 'audio':
        allowed_formats = ['mp3', 'wav', 'ogg', 'm4a', 'webm']
        max_size = 50 * 1024 * 1024  # 50MB
        transformation = None
    else:  # document
        allowed_formats = ['pdf', 'doc', 'docx', 'txt', 'xls', 'xlsx', 'ppt', 'pptx']
        max_size = 25 * 1024 * 1024  # 25MB
        transformation = None
    
    return get_upload_params(
        folder=f'chat/{attachment_type}/{user_id}',
        resource_type='auto',
        tags=['chat', attachment_type],
        transformation=transformation,
        allowed_formats=allowed_formats,
        max_file_size=max_size,
        upload_preset=upload_preset,
    )


def get_channel_thumbnail_params(channel_id: int, upload_preset: str = None) -> dict:
    """Get upload params for live channel thumbnails."""
    if upload_preset is None:
        upload_preset = _get_preset('default')
    return get_upload_params(
        folder=f'channels/{channel_id}',
        resource_type='image',
        tags=['channel', 'thumbnail'],
        transformation={'width': 800, 'height': 450, 'crop': 'fill'},
        allowed_formats=['jpg', 'jpeg', 'png', 'webp'],
        max_file_size=5 * 1024 * 1024,  # 5MB
        upload_preset=upload_preset,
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
    try:
        result = cloudinary.uploader.destroy(public_id, resource_type=resource_type)
        logger.info(f"Deleted asset from Cloudinary: {public_id}")
        return result
    except Exception as e:
        logger.error(f"Failed to delete asset {public_id} from Cloudinary: {e}")
        raise


def test_cloudinary_connection() -> dict:
    """
    Test Cloudinary connection and return diagnostics.
    
    Returns:
        Dictionary with connection status and configuration info
    """
    result = {
        'configured': False,
        'cloud_name': settings.CLOUDINARY_CLOUD_NAME or 'Not set',
        'api_key_set': bool(settings.CLOUDINARY_API_KEY),
        'api_secret_set': bool(settings.CLOUDINARY_API_SECRET),
        'error': None,
        'ping_test': None,
    }
    
    if not all([settings.CLOUDINARY_CLOUD_NAME, settings.CLOUDINARY_API_KEY, settings.CLOUDINARY_API_SECRET]):
        result['error'] = 'Missing Cloudinary configuration. Check environment variables.'
        logger.error(result['error'])
        return result
    
    try:
        configure_cloudinary()
        result['configured'] = True
        
        # Test API access by trying to get account info
        import cloudinary.api
        account_info = cloudinary.api.ping()
        result['ping_test'] = 'Success'
        result['status'] = account_info.get('status', 'unknown')
        logger.info("Cloudinary connection test successful")
        
    except Exception as e:
        result['error'] = str(e)
        logger.error(f"Cloudinary connection test failed: {e}")
    
    return result
