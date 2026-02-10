"""
Chat Views
Handles chat conversations, messages, attachments, and reactions.
Supports Cloudinary for media storage (images, audio, documents - NO videos).
"""

import json
import os
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.http import JsonResponse, HttpResponse
from django.db.models import Q, Max, Count
from django.views.decorators.http import require_POST, require_GET
from django.core.files.storage import default_storage
from django.utils import timezone
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt

from .models import ChatMessage, MessageAttachment, MessageReaction, MessageRequest
from connection.models import Link
from accounts.models import Profile
from notifications.services import NotificationService

# Try to import Cloudinary (optional for production)
try:
    import cloudinary
    import cloudinary.uploader
    CLOUDINARY_AVAILABLE = bool(getattr(settings, 'CLOUDINARY_CLOUD_NAME', None))
except ImportError:
    CLOUDINARY_AVAILABLE = False


# ===== CHAT LIST VIEW =====

@login_required
def chat_list_view(request):
    """
    Display list of all chat conversations.
    Shows last message and unread count for each conversation.
    """
    # Get all messages involving current user (not hidden)
    all_messages = ChatMessage.objects.filter(
        Q(sender=request.user, is_hidden_sender=False) |
        Q(receiver=request.user, is_hidden_receiver=False)
    ).select_related('sender', 'receiver').order_by('-created_at')
    
    # Group by chat partner
    chat_partners = {}
    for msg in all_messages:
        partner = msg.receiver if msg.sender == request.user else msg.sender
        if partner.id not in chat_partners:
            chat_partners[partner.id] = {
                'user': partner,
                'last_message': msg,
                'unread_count': 0
            }
        
        # Count unread messages from this partner
        if msg.sender == partner and not msg.is_read:
            chat_partners[partner.id]['unread_count'] += 1
    
    # Sort by last message time
    chat_list = sorted(
        chat_partners.values(),
        key=lambda x: x['last_message'].created_at,
        reverse=True
    )
    
    return render(request, 'chat/chat_list.html', {
        'chat_users': chat_list
    })


# ===== CHAT ROOM VIEW =====

def can_message_user(sender, receiver):
    """
    Check if sender can message receiver based on message request settings.
    Returns (can_message: bool, needs_request: bool, existing_request: MessageRequest or None)
    """
    # Check if there's an accepted message request in either direction
    existing_request = MessageRequest.objects.filter(
        (Q(sender=sender, receiver=receiver) | Q(sender=receiver, receiver=sender)),
        status='accepted'
    ).first()
    
    if existing_request:
        return True, False, existing_request
    
    # Check if there's an existing conversation in either direction
    has_conversation = ChatMessage.objects.filter(
        Q(sender=sender, receiver=receiver) | Q(sender=receiver, receiver=sender)
    ).exists()
    
    if has_conversation:
        return True, False, None
    
    # Check if receiver accepts message requests
    try:
        receiver_profile = Profile.objects.get(user=receiver)
        if receiver_profile.accept_message_requests:
            # Check if there's a pending request from sender to receiver
            pending_request = MessageRequest.objects.filter(
                sender=sender,
                receiver=receiver,
                status='pending'
            ).first()
            
            if pending_request:
                return False, True, pending_request
            
            # New conversation, needs a request
            return False, True, None
    except Profile.DoesNotExist:
        pass
    
    # Receiver doesn't accept requests and no existing conversation
    return False, False, None


@login_required
def chat_room_view(request, username):
    """
    Display chat room with a specific user.
    Messages are paginated (last 30 loaded initially).
    """
    chat_user = get_object_or_404(User, username=username)
    
    # Check if user can message this person
    can_msg, needs_request, existing_request = can_message_user(request.user, chat_user)
    
    if not can_msg and not needs_request:
        return HttpResponse("This user does not accept messages from people they don't follow.", status=403)
    
    # Mark unread messages as read
    ChatMessage.objects.filter(
        sender=chat_user,
        receiver=request.user,
        is_read=False
    ).update(is_read=True, read_at=timezone.now())
    
    # Get last 30 messages
    messages_qs = ChatMessage.objects.filter(
        Q(sender=request.user, receiver=chat_user, is_hidden_sender=False) |
        Q(sender=chat_user, receiver=request.user, is_hidden_receiver=False)
    ).select_related('sender', 'receiver', 'reply_to').prefetch_related(
        'attachments', 'reactions'
    ).order_by('-created_at')[:30]
    
    messages_list = list(messages_qs)
    has_more = len(messages_list) == 30
    messages_list.reverse()  # Oldest first for display
    
    oldest_message_id = messages_list[0].id if messages_list else None
    
    # Get reaction choices for template
    reaction_choices = MessageReaction.REACTION_CHOICES
    
    return render(request, 'chat/chat_room.html', {
        'chat_user': chat_user,
        'messages': messages_list,
        'has_more': has_more,
        'oldest_message_id': oldest_message_id,
        'reaction_choices': reaction_choices,
        'needs_request': needs_request,
        'existing_request': existing_request,
    })


# ===== LOAD OLDER MESSAGES (AJAX) =====

@login_required
@require_GET
def load_older_messages(request, username):
    """
    API endpoint to load older messages for pagination.
    Returns JSON with messages older than the specified ID.
    """
    chat_user = get_object_or_404(User, username=username)
    
    before_id = request.GET.get('before')
    if not before_id:
        return JsonResponse({'error': 'Missing before parameter'}, status=400)
    
    try:
        before_id = int(before_id)
    except ValueError:
        return JsonResponse({'error': 'Invalid before parameter'}, status=400)
    
    # Get 30 older messages
    older_messages = ChatMessage.objects.filter(
        Q(sender=request.user, receiver=chat_user, is_hidden_sender=False) |
        Q(sender=chat_user, receiver=request.user, is_hidden_receiver=False),
        id__lt=before_id
    ).select_related('sender').prefetch_related(
        'attachments', 'reactions'
    ).order_by('-created_at')[:30]
    
    messages_list = list(older_messages)
    has_more = len(messages_list) == 30
    oldest_id = messages_list[-1].id if messages_list else None
    
    # Format messages for JSON
    messages_data = []
    for msg in messages_list:
        attachments = []
        for att in msg.attachments.all():
            attachments.append({
                'id': att.id,
                'type': att.attachment_type,
                'url': att.get_url(),
                'filename': att.original_filename,
                'size': att.get_human_size(),
                'icon': att.get_icon_class(),
                'duration': att.duration,
            })
        
        reactions = []
        for reaction in msg.reactions.all():
            reactions.append({
                'emoji': reaction.emoji,
                'display': reaction.get_emoji_display(),
                'user': reaction.user.username,
            })
        
        messages_data.append({
            'id': msg.id,
            'content': msg.content,
            'is_sent': msg.sender == request.user,
            'time': msg.created_at.strftime('%I:%M %p'),
            'date': msg.created_at.strftime('%b %d, %Y'),
            'is_read': msg.is_read,
            'attachments': attachments,
            'reactions': reactions,
        })
    
    return JsonResponse({
        'messages': messages_data,
        'has_more': has_more,
        'oldest_id': oldest_id,
    })


# ===== UPLOAD ATTACHMENT =====

@login_required
@require_POST
def upload_attachment(request):
    """
    Handle file upload for chat attachments.
    Supports images, audio, and documents (NO videos to save Cloudinary quota).
    Uses Cloudinary in production, local storage in development.
    """
    if 'file' not in request.FILES:
        return JsonResponse({'error': 'No file provided'}, status=400)
    
    uploaded_file = request.FILES['file']
    filename = uploaded_file.name
    
    # Validate file extension
    if not MessageAttachment.is_allowed_extension(filename):
        return JsonResponse({
            'error': 'File type not allowed. Allowed: images, audio, PDF, Word, Excel, PowerPoint, text files.'
        }, status=400)
    
    # Check file size (max 10MB for free tier)
    max_size = 10 * 1024 * 1024  # 10MB
    if uploaded_file.size > max_size:
        return JsonResponse({'error': 'File too large. Maximum size is 10MB.'}, status=400)
    
    # Determine attachment type
    attachment_type = MessageAttachment.get_type_from_extension(filename)
    
    # Block videos explicitly (even if someone tries to sneak one in)
    ext = filename.split('.')[-1].lower() if '.' in filename else ''
    video_extensions = ['mp4', 'webm', 'mov', 'avi', 'mkv', 'flv', 'wmv']
    if ext in video_extensions:
        return JsonResponse({
            'error': 'Video uploads are disabled to save bandwidth. Please share videos via links.'
        }, status=400)
    
    try:
        if CLOUDINARY_AVAILABLE:
            # Upload to Cloudinary
            return upload_to_cloudinary(request, uploaded_file, filename, attachment_type)
        else:
            # Fallback to local storage
            return upload_to_local(request, uploaded_file, filename, attachment_type)
    except Exception as e:
        return JsonResponse({'error': f'Upload failed: {str(e)}'}, status=500)


def upload_to_cloudinary(request, uploaded_file, filename, attachment_type):
    """Upload file to Cloudinary and return the URL."""
    ext = filename.split('.')[-1].lower()
    timestamp = timezone.now().strftime('%Y%m%d_%H%M%S')
    public_id = f"chat/{attachment_type}/{request.user.id}_{timestamp}"
    
    # Configure upload options based on file type
    upload_options = {
        'public_id': public_id,
        'resource_type': 'auto',  # Auto-detect file type
        'folder': f'mososi_chat/{attachment_type}',
        'overwrite': True,
    }
    
    # For images, apply transformations
    if attachment_type == 'image':
        upload_options['transformation'] = [
            {'quality': 'auto:good', 'fetch_format': 'auto'},  # Optimize quality
            {'width': 1920, 'height': 1920, 'crop': 'limit'},  # Max dimensions
        ]
    
    # For audio, use 'video' resource type (Cloudinary treats audio as video)
    if attachment_type == 'audio':
        upload_options['resource_type'] = 'video'
    
    # For documents, use 'raw' resource type
    if attachment_type == 'document':
        upload_options['resource_type'] = 'raw'
    
    # Upload to Cloudinary
    result = cloudinary.uploader.upload(uploaded_file, **upload_options)
    
    # Get dimensions for images
    width = result.get('width')
    height = result.get('height')
    duration = None
    
    # Get duration for audio
    if attachment_type == 'audio' and 'duration' in result:
        duration = int(result['duration'])
    
    return JsonResponse({
        'success': True,
        'file_url': result['secure_url'],
        'cloudinary_public_id': result['public_id'],
        'filename': filename,
        'type': attachment_type,
        'size': uploaded_file.size,
        'width': width,
        'height': height,
        'duration': duration,
    })


def upload_to_local(request, uploaded_file, filename, attachment_type):
    """Upload file to local storage (development fallback)."""
    ext = filename.split('.')[-1].lower()
    timestamp = timezone.now().strftime('%Y%m%d_%H%M%S')
    new_filename = f"{request.user.id}_{timestamp}.{ext}"
    upload_path = f"chat_attachments/{attachment_type}/{new_filename}"
    
    # Save file
    saved_path = default_storage.save(upload_path, uploaded_file)
    file_url = default_storage.url(saved_path)
    
    return JsonResponse({
        'success': True,
        'file_path': saved_path,
        'file_url': file_url,
        'filename': filename,
        'type': attachment_type,
        'size': uploaded_file.size,
    })


# ===== GENERATE CLOUDINARY UPLOAD SIGNATURE =====

@login_required
@require_GET
def get_cloudinary_signature(request):
    """
    Generate a signature for direct browser-to-Cloudinary uploads.
    This allows the frontend to upload directly without going through our server.
    """
    if not CLOUDINARY_AVAILABLE:
        return JsonResponse({'error': 'Cloudinary not configured'}, status=400)
    
    timestamp = int(timezone.now().timestamp())
    attachment_type = request.GET.get('type', 'document')
    
    # Validate attachment type
    if attachment_type not in ['image', 'audio', 'document']:
        return JsonResponse({'error': 'Invalid attachment type'}, status=400)
    
    # Create params for signature
    params = {
        'timestamp': timestamp,
        'folder': f'mososi_chat/{attachment_type}',
    }
    
    # Add transformations for images
    if attachment_type == 'image':
        params['transformation'] = 'q_auto:good,f_auto/w_1920,h_1920,c_limit'
    
    # Generate signature
    signature = cloudinary.utils.api_sign_request(
        params,
        settings.CLOUDINARY_API_SECRET
    )
    
    return JsonResponse({
        'signature': signature,
        'timestamp': timestamp,
        'cloud_name': settings.CLOUDINARY_CLOUD_NAME,
        'api_key': settings.CLOUDINARY_API_KEY,
        'folder': params['folder'],
    })


# ===== ADD REACTION =====

@login_required
@require_POST
def add_reaction(request, message_uuid):
    """
    Add or update a reaction to a message.
    """
    message = get_object_or_404(ChatMessage, uuid=message_uuid)
    
    # Verify user is part of this conversation
    if request.user not in [message.sender, message.receiver]:
        return JsonResponse({'error': 'Not authorized'}, status=403)
    
    try:
        data = json.loads(request.body)
        emoji = data.get('emoji')
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    
    if not emoji:
        return JsonResponse({'error': 'Emoji required'}, status=400)
    
    # Validate emoji is in choices
    valid_emojis = [choice[0] for choice in MessageReaction.REACTION_CHOICES]
    if emoji not in valid_emojis:
        return JsonResponse({'error': 'Invalid emoji'}, status=400)
    
    # Create or update reaction
    reaction, created = MessageReaction.objects.update_or_create(
        message=message,
        user=request.user,
        defaults={'emoji': emoji}
    )
    
    # Get updated reactions summary
    reactions_summary = message.get_reactions_summary()
    
    return JsonResponse({
        'success': True,
        'reaction': {
            'emoji': reaction.emoji,
            'display': reaction.get_emoji_display(),
        },
        'summary': reactions_summary,
    })


# ===== REMOVE REACTION =====

@login_required
@require_POST
def remove_reaction(request, message_uuid):
    """
    Remove user's reaction from a message.
    """
    message = get_object_or_404(ChatMessage, uuid=message_uuid)
    
    MessageReaction.objects.filter(
        message=message,
        user=request.user
    ).delete()
    
    reactions_summary = message.get_reactions_summary()
    
    return JsonResponse({
        'success': True,
        'summary': reactions_summary,
    })


# ===== DELETE CHAT =====

@login_required
def delete_chat(request, user_id):
    """
    Soft delete a chat conversation (hide messages for current user only).
    """
    partner = get_object_or_404(User, id=user_id)
    
    # Hide messages where user is sender
    ChatMessage.objects.filter(
        sender=request.user,
        receiver=partner
    ).update(is_hidden_sender=True)
    
    # Hide messages where user is receiver
    ChatMessage.objects.filter(
        sender=partner,
        receiver=request.user
    ).update(is_hidden_receiver=True)
    
    return redirect('chat:chat_list')


# ===== DELETE MESSAGE =====

@login_required
@require_POST
def delete_message(request, message_uuid):
    """
    Delete a specific message (only for sender, within time limit).
    """
    message = get_object_or_404(ChatMessage, uuid=message_uuid, sender=request.user)
    
    # Allow deletion within 5 minutes
    time_limit = timezone.now() - timezone.timedelta(minutes=5)
    if message.created_at < time_limit:
        return JsonResponse({
            'error': 'Messages can only be deleted within 5 minutes of sending'
        }, status=400)
    
    # Delete attachments
    for attachment in message.attachments.all():
        if attachment.file:
            attachment.file.delete(save=False)
        attachment.delete()
    
    message.delete()
    
    return JsonResponse({'success': True})


# ===== MESSAGE REQUESTS =====

@login_required
def message_requests_view(request):
    """
    Display list of pending message requests for the current user.
    """
    pending_requests = MessageRequest.objects.filter(
        receiver=request.user,
        status='pending'
    ).select_related('sender').order_by('-created_at')
    
    return render(request, 'chat/message_requests.html', {
        'pending_requests': pending_requests
    })


@login_required
@require_POST
def send_message_request(request, username):
    """
    Send a message request to a user.
    """
    receiver = get_object_or_404(User, username=username)
    
    # Check if already has an accepted request or conversation
    can_msg, needs_request, existing_request = can_message_user(request.user, receiver)
    
    if can_msg:
        return JsonResponse({
            'success': True,
            'message': 'You can already message this user.',
            'redirect_url': f'/chat/{receiver.username}/'
        })
    
    if existing_request:
        return JsonResponse({
            'success': False,
            'error': 'You already have a pending request.'
        }, status=400)
    
    # Check if receiver accepts message requests
    try:
        receiver_profile = Profile.objects.get(user=receiver)
        if not receiver_profile.accept_message_requests:
            return JsonResponse({
                'success': False,
                'error': 'This user does not accept message requests.'
            }, status=403)
    except Profile.DoesNotExist:
        pass
    
    # Create the message request with optional first message
    try:
        data = json.loads(request.body)
        content = data.get('content', '').strip()
    except json.JSONDecodeError:
        content = ''
    
    message_request = MessageRequest.objects.create(
        sender=request.user,
        receiver=receiver
    )
    
    # If content provided, save it as the first message
    if content:
        first_message = ChatMessage.objects.create(
            sender=request.user,
            receiver=receiver,
            content=content
        )
        message_request.first_message = first_message
        message_request.save()
    
    # Send push notification to receiver
    NotificationService.create_notification(
        sender=request.user,
        recipient=receiver,
        type='message_request',
        target_object=message_request
    )
    
    return JsonResponse({
        'success': True,
        'message': 'Message request sent successfully.',
        'request_id': str(message_request.uuid)
    })


@login_required
@require_POST
def respond_message_request(request, request_uuid):
    """
    Accept or reject a message request.
    """
    message_request = get_object_or_404(
        MessageRequest,
        uuid=request_uuid,
        receiver=request.user,
        status='pending'
    )
    
    try:
        data = json.loads(request.body)
        action = data.get('action')
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    
    if action not in ['accept', 'reject']:
        return JsonResponse({'error': 'Invalid action'}, status=400)
    
    if action == 'accept':
        message_request.accept()
        return JsonResponse({
            'success': True,
            'message': 'Request accepted. You can now chat with this user.',
            'redirect_url': f'/chat/{message_request.sender.username}/'
        })
    else:
        message_request.reject()
        return JsonResponse({
            'success': True,
            'message': 'Request rejected.'
        })


@login_required
def check_message_permission(request, username):
    """
    API endpoint to check if user can message another user.
    Returns permission status and whether a request is needed.
    """
    target_user = get_object_or_404(User, username=username)
    can_msg, needs_request, existing_request = can_message_user(request.user, target_user)
    
    return JsonResponse({
        'can_message': can_msg,
        'needs_request': needs_request,
        'has_pending_request': existing_request is not None and existing_request.status == 'pending',
        'target_user': {
            'username': target_user.username,
            'id': target_user.id,
        }
    })
