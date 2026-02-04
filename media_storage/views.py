"""
Media Storage Views

API endpoints for:
1. Getting upload signatures for direct Cloudinary uploads
2. Saving upload metadata after successful uploads
3. Managing uploaded media
"""

import json
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import ensure_csrf_cookie
from django.shortcuts import get_object_or_404

from .models import CloudinaryMedia, UserMediaProfile
from . import cloudinary_utils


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
    
    # Get appropriate params based on purpose
    if purpose == 'profile_picture':
        params = cloudinary_utils.get_profile_picture_params(user_id)
    elif purpose == 'cover_photo':
        params = cloudinary_utils.get_cover_photo_params(user_id)
    elif purpose in ['post_image', 'post_video']:
        feed_type = request.GET.get('feed_type', 'normal')
        params = cloudinary_utils.get_post_media_params(user_id, feed_type)
    elif purpose == 'channel_thumbnail':
        channel_id = request.GET.get('channel_id', user_id)
        params = cloudinary_utils.get_channel_thumbnail_params(channel_id)
    else:
        # Generic upload
        params = cloudinary_utils.get_upload_params(
            folder=f'uploads/{user_id}',
            resource_type='auto',
            tags=['user_upload']
        )
    
    return JsonResponse({
        'success': True,
        'params': params,
        'purpose': purpose,
    })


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
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'error': 'Invalid JSON'}, status=400)
    
    required_fields = ['public_id', 'secure_url']
    for field in required_fields:
        if not data.get(field):
            return JsonResponse({
                'success': False, 
                'error': f'Missing required field: {field}'
            }, status=400)
    
    purpose = data.get('purpose', 'other')
    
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
    
    # If this is a profile picture or cover photo, update user's media profile
    if purpose in ['profile_picture', 'cover_photo']:
        profile, created = UserMediaProfile.objects.get_or_create(user=request.user)
        
        # Delete old media if exists
        if purpose == 'profile_picture' and profile.profile_picture:
            old_media = profile.profile_picture
            profile.profile_picture = media
            profile.save()
            old_media.delete()  # This also deletes from Cloudinary
        elif purpose == 'cover_photo' and profile.cover_photo:
            old_media = profile.cover_photo
            profile.cover_photo = media
            profile.save()
            old_media.delete()
        else:
            if purpose == 'profile_picture':
                profile.profile_picture = media
            else:
                profile.cover_photo = media
            profile.save()
    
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


@login_required
@require_http_methods(["DELETE"])
def delete_media(request, media_id):
    """Delete a media file."""
    media = get_object_or_404(CloudinaryMedia, id=media_id)
    
    # Only allow owner to delete
    if media.uploaded_by != request.user and not request.user.is_staff:
        return JsonResponse({
            'success': False, 
            'error': 'Permission denied'
        }, status=403)
    
    public_id = media.public_id
    media.delete()  # This also deletes from Cloudinary
    
    return JsonResponse({
        'success': True,
        'message': f'Deleted {public_id}'
    })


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


@ensure_csrf_cookie
@require_http_methods(["GET"])
def get_cloudinary_config(request):
    """
    Get Cloudinary configuration for the upload widget.
    Does NOT include API secret.
    """
    from django.conf import settings
    
    return JsonResponse({
        'cloud_name': settings.CLOUDINARY_CLOUD_NAME,
        'api_key': settings.CLOUDINARY_API_KEY,
        # Never expose API secret!
    })
