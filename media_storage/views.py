"""
Media Storage Views

API endpoints for:
1. Getting upload signatures for direct Cloudinary uploads
2. Saving upload metadata after successful uploads
3. Managing uploaded media
"""

import json
import logging
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import ensure_csrf_cookie
from django.shortcuts import get_object_or_404
from django.conf import settings

from .models import CloudinaryMedia, UserMediaProfile
from . import cloudinary_utils

logger = logging.getLogger(__name__)


@login_required
@require_http_methods(["GET"])
def get_upload_signature(request):
    """
    Get upload parameters and signature for direct Cloudinary upload.
    
    Query params:
        purpose: profile_picture, cover_photo, post_image, post_video, etc.
        
    Returns:
        JSON with upload URL, signature, timestamp, and other params
    """
    purpose = request.GET.get('purpose', 'other')
    user_id = request.user.id
    
    logger.info(f"Generating upload signature for user {user_id}, purpose: {purpose}")
    
    try:
        # Get appropriate params based on purpose
        # Upload presets are automatically selected based on purpose from CLOUDINARY_UPLOAD_PRESETS
        if purpose == 'profile_picture':
            params = cloudinary_utils.get_profile_picture_params(user_id)
        elif purpose == 'cover_photo':
            params = cloudinary_utils.get_cover_photo_params(user_id)
        elif purpose in ['post_image', 'post_video']:
            feed_type = request.GET.get('feed_type', 'normal')
            params = cloudinary_utils.get_post_media_params(user_id, feed_type)
        elif purpose == 'chat_attachment':
            attachment_type = request.GET.get('attachment_type', 'document')
            params = cloudinary_utils.get_chat_attachment_params(user_id, attachment_type)
        elif purpose == 'channel_thumbnail':
            channel_id = request.GET.get('channel_id', user_id)
            params = cloudinary_utils.get_channel_thumbnail_params(channel_id)
        else:
            # Generic upload - use default preset
            upload_preset = cloudinary_utils._get_preset('default')
            params = cloudinary_utils.get_upload_params(
                folder=f'uploads/{user_id}',
                resource_type='auto',
                tags=['user_upload'],
                upload_preset=upload_preset,
            )
        
        logger.info(f"Successfully generated upload signature for user {user_id}")
        
        return JsonResponse({
            'success': True,
            'params': params,
            'purpose': purpose,
        })
    except Exception as e:
        logger.error(f"Failed to generate upload signature for user {user_id}: {e}")
        return JsonResponse({
            'success': False,
            'error': 'Failed to generate upload signature',
            'details': str(e) if settings.DEBUG else None
        }, status=500)


@login_required
@require_http_methods(["POST"])
def save_upload_metadata(request):
    """
    Save metadata after a successful Cloudinary upload.
    
    The client uploads directly to Cloudinary, then sends
    the response data here to save in our database.
    
    POST body (JSON):
        public_id: Cloudinary public ID
        secure_url: HTTPS URL to the file
        resource_type: image, video, or raw
        format: File format (jpg, png, mp4, etc.)
        width: Image/video width
        height: Image/video height
        bytes: File size
        duration: Video duration (optional)
        purpose: What this media is for
        
    Returns:
        JSON with saved media object ID
    """
    logger.info(f"Saving upload metadata for user {request.user.id}")
    
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in save_upload_metadata: {e}")
        return JsonResponse({'success': False, 'error': 'Invalid JSON'}, status=400)
    
    required_fields = ['public_id', 'secure_url']
    for field in required_fields:
        if not data.get(field):
            logger.error(f"Missing required field in save_upload_metadata: {field}")
            return JsonResponse({
                'success': False, 
                'error': f'Missing required field: {field}'
            }, status=400)
    
    purpose = data.get('purpose', 'other')
    
    try:
        # Create the media record
        media = CloudinaryMedia.objects.create(
            public_id=data['public_id'],
            secure_url=data['secure_url'],
            resource_type=data.get('resource_type', 'image'),
            format=data.get('format', ''),
            width=data.get('width'),
            height=data.get('height'),
            bytes=data.get('bytes'),
            duration=data.get('duration'),
            folder=data.get('folder', ''),
            tags=data.get('tags', []),
            version=str(data.get('version', '')),
            etag=data.get('etag', ''),
            uploaded_by=request.user,
            purpose=purpose,
        )
        
        logger.info(f"Created CloudinaryMedia record {media.id} for user {request.user.id}")
        
        # If this is a profile picture or cover photo, update user's media profile
        if purpose in ['profile_picture', 'cover_photo']:
            profile, created = UserMediaProfile.objects.get_or_create(user=request.user)
            
            # Delete old media if exists
            if purpose == 'profile_picture' and profile.profile_picture:
                old_media = profile.profile_picture
                profile.profile_picture = media
                profile.save()
                old_media.delete()  # This also deletes from Cloudinary
                logger.info(f"Replaced profile picture for user {request.user.id}")
            elif purpose == 'cover_photo' and profile.cover_photo:
                old_media = profile.cover_photo
                profile.cover_photo = media
                profile.save()
                old_media.delete()
                logger.info(f"Replaced cover photo for user {request.user.id}")
            else:
                if purpose == 'profile_picture':
                    profile.profile_picture = media
                else:
                    profile.cover_photo = media
                profile.save()
                logger.info(f"Set {purpose} for user {request.user.id}")
        
        return JsonResponse({
            'success': True,
            'media': {
                'id': media.id,
                'public_id': media.public_id,
                'url': media.secure_url,
                'thumbnail_url': media.thumbnail_url,
                'resource_type': media.resource_type,
                'width': media.width,
                'height': media.height,
            }
        })
    except Exception as e:
        logger.error(f"Failed to save upload metadata for user {request.user.id}: {e}")
        return JsonResponse({
            'success': False,
            'error': 'Failed to save upload metadata',
            'details': str(e) if settings.DEBUG else None
        }, status=500)


@login_required
@require_http_methods(["DELETE"])
def delete_media(request, media_id):
    """Delete a media file."""
    try:
        media = get_object_or_404(CloudinaryMedia, id=media_id)
        
        # Only allow owner to delete
        if media.uploaded_by != request.user and not request.user.is_staff:
            logger.warning(f"User {request.user.id} attempted to delete media {media_id} owned by {media.uploaded_by.id}")
            return JsonResponse({
                'success': False, 
                'error': 'Permission denied'
            }, status=403)
        
        public_id = media.public_id
        media.delete()  # This also deletes from Cloudinary
        
        logger.info(f"Deleted media {public_id} by user {request.user.id}")
        
        return JsonResponse({
            'success': True,
            'message': f'Deleted {public_id}'
        })
    except Exception as e:
        logger.error(f"Failed to delete media {media_id}: {e}")
        return JsonResponse({
            'success': False,
            'error': 'Failed to delete media',
            'details': str(e) if settings.DEBUG else None
        }, status=500)


@login_required
@require_http_methods(["GET"])
def get_user_media(request):
    """
    Get all media uploaded by the current user.
    
    Query params:
        purpose: Filter by purpose (optional)
        limit: Number of items (default 20)
        offset: Pagination offset (default 0)
    """
    try:
        purpose = request.GET.get('purpose')
        limit = int(request.GET.get('limit', 20))
        offset = int(request.GET.get('offset', 0))
        
        queryset = CloudinaryMedia.objects.filter(uploaded_by=request.user)
        
        if purpose:
            queryset = queryset.filter(purpose=purpose)
        
        total = queryset.count()
        media_list = queryset[offset:offset + limit]
        
        return JsonResponse({
            'success': True,
            'total': total,
            'media': [
                {
                    'id': m.id,
                    'public_id': m.public_id,
                    'url': m.secure_url,
                    'thumbnail_url': m.thumbnail_url,
                    'resource_type': m.resource_type,
                    'purpose': m.purpose,
                    'created_at': m.created_at.isoformat(),
                }
                for m in media_list
            ]
        })
    except Exception as e:
        logger.error(f"Failed to get user media for user {request.user.id}: {e}")
        return JsonResponse({
            'success': False,
            'error': 'Failed to retrieve media',
            'details': str(e) if settings.DEBUG else None
        }, status=500)


@ensure_csrf_cookie
@require_http_methods(["GET"])
def get_cloudinary_config(request):
    """
    Get Cloudinary configuration for the upload widget.
    Does NOT include API secret.
    """
    presets = getattr(settings, 'CLOUDINARY_UPLOAD_PRESETS', {})
    
    return JsonResponse({
        'cloud_name': settings.CLOUDINARY_CLOUD_NAME,
        'api_key': settings.CLOUDINARY_API_KEY,
        'upload_preset': presets.get('default'),  # For backward compatibility
        'upload_presets': {
            'default': presets.get('default'),
            'posts': presets.get('posts'),
            'chat': presets.get('chat'),
            'audio': presets.get('audio'),
            'profile': presets.get('profile'),
            'cover': presets.get('cover'),
        },
        # Never expose API secret!
    })


@require_http_methods(["GET"])
def test_cloudinary_connection(request):
    """
    Test Cloudinary connection (staff only).
    """
    if not request.user.is_staff:
        return JsonResponse({'error': 'Permission denied'}, status=403)
    
    result = cloudinary_utils.test_cloudinary_connection()
    return JsonResponse(result)
