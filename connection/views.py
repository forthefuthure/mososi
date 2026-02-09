from django.shortcuts import get_object_or_404, redirect, render
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.db import models  # needed for Q queries
from django.core.paginator import Paginator
from django.http import JsonResponse
from .models import Link, Follow

# -----------------------------
# FOLLOW ACTIONS (X-style following system)
# -----------------------------

@login_required
def follow_user(request, user_id):
    """
    Follow a user (one-way relationship like X/Twitter).
    """
    target = get_object_or_404(User, id=user_id)
    if target == request.user:
        messages.error(request, "You cannot follow yourself.")
        return redirect('accounts:profile-view', username=target.username)
    
    follow, created = Follow.objects.get_or_create(follower=request.user, following=target)
    if not created:
        messages.info(request, f"You are already following {target.username}.")
    else:
        messages.success(request, f"You are now following {target.username}!")
    
    return redirect('accounts:profile-view', username=target.username)


@login_required
def unfollow_user(request, user_id):
    """
    Unfollow a user.
    """
    target = get_object_or_404(User, id=user_id)
    try:
        follow = Follow.objects.get(follower=request.user, following=target)
        follow.delete()
        messages.warning(request, f"You have unfollowed {target.username}.")
    except Follow.DoesNotExist:
        messages.error(request, "You are not following this user.")
    
    return redirect('accounts:profile-view', username=target.username)


@login_required
def following_list(request):
    """
    Show list of users the current user is following.
    """
    following = Follow.objects.filter(follower=request.user).select_related('following')
    paginator = Paginator(following, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'connection/following_list.html', {
        'following': page_obj,
    })


@login_required
def followers_list(request):
    """
    Show list of users following the current user.
    """
    followers = Follow.objects.filter(following=request.user).select_related('follower')
    paginator = Paginator(followers, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'connection/followers_list.html', {
        'followers': page_obj,
    })


# -----------------------------
# LINK ACTIONS (friendship system) - DEPRECATED
# Use Follow system instead
# -----------------------------

def _migrate_link_to_follow(sender, receiver):
    """Helper to create follow from accepted link."""
    Follow.objects.get_or_create(follower=sender, following=receiver)
    Follow.objects.get_or_create(follower=receiver, following=sender)


def _check_follow_status(user, target):
    """Check if user follows target."""
    return Follow.objects.filter(follower=user, following=target).exists()


def _get_follow_counts(user):
    """Get following and followers count for a user."""
    following_count = Follow.objects.filter(follower=user).count()
    followers_count = Follow.objects.filter(following=user).count()
    return following_count, followers_count

@login_required
def send_link(request, user_id):
    """
    Send a Link Call (friend request) to another user.
    """
    target = get_object_or_404(User, id=user_id)
    if target == request.user:
        messages.error(request, "You cannot link yourself.")
        return redirect('accounts:profile-view', username=target.username)

    # Prevent duplicate Link Calls
    link, created = Link.objects.get_or_create(sender=request.user, receiver=target)
    if not created:
        messages.info(request, "You already sent a Link Call.")
    else:
        messages.success(request, f"Link Call sent to {target.username}!")
    return redirect('accounts:profile-view', username=target.username)


@login_required
def accept_link(request, user_id):
    """
    Accept a pending Link Call received from another user.
    """
    sender = get_object_or_404(User, id=user_id)
    try:
        link = Link.objects.get(sender=sender, receiver=request.user, status='pending')
        link.status = 'accepted'
        link.save()
        messages.success(request, f"You are now linked with {sender.username}.")
    except Link.DoesNotExist:
        messages.error(request, "No pending Link Call found.")
    return redirect('accounts:profile-view', username=sender.username)


@login_required
def cancel_link(request, user_id):
    """
    Cancel a Link Call that you sent.
    """
    target = get_object_or_404(User, id=user_id)
    try:
        link = Link.objects.get(sender=request.user, receiver=target, status='pending')
        link.delete()
        messages.info(request, "Link Call cancelled.")
    except Link.DoesNotExist:
        messages.error(request, "No pending Link Call to cancel.")
    return redirect('accounts:profile-view', username=target.username)


@login_required
def unlink(request, user_id):
    """
    Remove an accepted Link (unfriend/unlink).
    """
    target = get_object_or_404(User, id=user_id)
    try:
        link = Link.objects.get(
            (models.Q(sender=request.user, receiver=target) |
             models.Q(sender=target, receiver=request.user)),
            status='accepted'
        )
        link.delete()
        messages.warning(request, f"You have unlinked from {target.username}.")
    except Link.DoesNotExist:
        messages.error(request, "You are not linked with this user.")
    return redirect('accounts:profile-view', username=target.username)


# -----------------------------
# LINK LIST VIEWS
# -----------------------------

@login_required
def link_requests_view(request):
    """
    Show all incoming pending Link Calls (paginated).
    """
    requests = Link.objects.filter(receiver=request.user, status='pending')
    paginator = Paginator(requests, 10)  # 10 requests per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    return render(request, 'connection/link_requests.html', {'requests': page_obj})


@login_required
def linked_users_view(request):
    """
    Show all users you are linked with (accepted links) - paginated.
    """
    linked = Link.objects.filter(
        (models.Q(sender=request.user) | models.Q(receiver=request.user)),
        status='accepted'
    )

    # Extract the other user in the link
    linked_users = [
        link.receiver if link.sender == request.user else link.sender
        for link in linked
    ]
    
    # Paginate the list
    paginator = Paginator(linked_users, 12)  # 12 users per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'connection/linked_users.html', {'linked_users': page_obj})


@login_required
def link_list_view(request):
    """
    Show all Link activity: sent and received (paginated).
    """
    # Sent links with pagination
    sent_links = Link.objects.filter(sender=request.user)
    sent_paginator = Paginator(sent_links, 10)
    sent_page = request.GET.get('sent_page')
    sent_page_obj = sent_paginator.get_page(sent_page)
    
    # Received links with pagination
    received_links = Link.objects.filter(receiver=request.user)
    received_paginator = Paginator(received_links, 10)
    received_page = request.GET.get('received_page')
    received_page_obj = received_paginator.get_page(received_page)
    
    return render(request, 'connection/link_list.html', {
        'sent_links': sent_page_obj,
        'received_links': received_page_obj
    })



# now upgrading to messaging up to being the big site

from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.contrib.auth.models import User
from .models import Link
from django.db.models import Q


from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Q
from django.shortcuts import render
from .models import Link

from django.db.models import Q

@login_required(login_url='accounts:login-view')
def search_users(request):
    query = request.GET.get('q', '').strip()
    users = []

    if query:
        # Broader and smarter search
        all_users = User.objects.filter(
            Q(username__icontains=query) |
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query) |
            Q(email__icontains=query)
        ).exclude(id=request.user.id).distinct()

        # Annotate link status for each user
        for u in all_users:
            link = Link.objects.filter(
                Q(sender=request.user, receiver=u) | Q(sender=u, receiver=request.user)
            ).first()

            u.link_status = link.status if link else None
            u.link_is_sender = link and link.sender == request.user
            users.append(u)

        # Optional: Sort by how close username matches the query
        users.sort(key=lambda u: (not u.username.lower().startswith(query.lower()), u.username.lower()))

    return render(request, 'connection/search_users.html', {'users': users, 'query': query})

from django.http import JsonResponse
from django.template.loader import render_to_string

from django.core.paginator import Paginator

@login_required(login_url='accounts:login-view')
def ajax_search_users(request):
    query = request.GET.get('q', '').strip()
    page_number = request.GET.get('page', 1)
    users = []

    all_users = User.objects.exclude(id=request.user.id)
    if query:
        all_users = all_users.filter(
            Q(username__icontains=query) |
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query) |
            Q(email__icontains=query)
        )

    paginator = Paginator(all_users.order_by('username'), 6)  # 6 users per scroll
    page_obj = paginator.get_page(page_number)

    for u in page_obj:
        link = Link.objects.filter(
            Q(sender=request.user, receiver=u) | Q(sender=u, receiver=request.user)
        ).first()
        u.link_status = link.status if link else None
        u.link_is_sender = link and link.sender == request.user
        users.append(u)

    html = render_to_string('connection/partials/user_cards.html', {'users': users, 'request': request})
    return JsonResponse({
        'html': html,
        'has_more': page_obj.has_next()
    })

@login_required
def send_link_request(request):
    if request.method == 'POST':
        receiver_id = request.POST.get('receiver_id')
        receiver = User.objects.get(id=receiver_id)
        link, created = Link.objects.get_or_create(sender=request.user, receiver=receiver)
        if not created:
            return JsonResponse({'status': 'exists'})
        return JsonResponse({'status': 'sent'})
    return JsonResponse({'status': 'error'})


# now chat system views 
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from .models import Message
from django.contrib.auth.models import User

from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.models import User
from django.http import HttpResponse
from .models import Message
from django.db.models import Q

@login_required
def chat_view(request, username):
    chat_user = get_object_or_404(User, username=username)

    # Allow chat with any user (public messaging like X/Twitter DMs)
    # Optional: Check if user is blocked
    if chat_user == request.user:
        return HttpResponse("You cannot chat with yourself.")

    # Mark all messages from this user as read
    Message.objects.filter(sender=chat_user, receiver=request.user, is_read=False).update(is_read=True)

    if request.method == 'POST':
        content = request.POST.get('message', '').strip()
        if content:
            Message.objects.create(sender=request.user, receiver=chat_user, content=content)
        return redirect('connection:chat', username=username)

    # Fetch messages excluding those hidden by the current user
    # Only load the last 30 messages initially for performance
    all_messages = Message.objects.filter(
        (Q(sender=request.user, receiver=chat_user) & Q(is_hidden_sender=False)) |
        (Q(sender=chat_user, receiver=request.user) & Q(is_hidden_receiver=False))
    ).order_by('-created_at')  # Newest first for slicing
    
    # Get total count and check if there are more
    total_count = all_messages.count()
    has_more = total_count > 30
    
    # Get the last 30 messages and reverse for display (oldest to newest)
    messages_list = list(all_messages[:30])
    messages_list.reverse()  # Now oldest first for display
    
    # Get the oldest message ID for pagination
    oldest_message_id = messages_list[0].id if messages_list else None

    return render(request, 'connection/chat.html', {
        'chat_user': chat_user,
        'messages': messages_list,
        'has_more': has_more,
        'oldest_message_id': oldest_message_id,
    })


@login_required
def load_older_messages(request, username):
    """
    API endpoint to load older messages for pagination.
    Returns JSON with messages older than the specified message ID.
    """
    chat_user = get_object_or_404(User, username=username)
    
    before_id = request.GET.get('before')
    if not before_id:
        return JsonResponse({'error': 'Missing before parameter'}, status=400)
    
    try:
        before_id = int(before_id)
    except ValueError:
        return JsonResponse({'error': 'Invalid before parameter'}, status=400)
    
    # Get messages older than the specified ID
    older_messages = Message.objects.filter(
        (Q(sender=request.user, receiver=chat_user) & Q(is_hidden_sender=False)) |
        (Q(sender=chat_user, receiver=request.user) & Q(is_hidden_receiver=False)),
        id__lt=before_id
    ).order_by('-created_at')[:30]  # Get 30 more messages
    
    # Check if there are even older messages
    messages_list = list(older_messages)
    has_more = False
    oldest_id = None
    
    if messages_list:
        oldest_id = messages_list[-1].id
        has_more = Message.objects.filter(
            (Q(sender=request.user, receiver=chat_user) & Q(is_hidden_sender=False)) |
            (Q(sender=chat_user, receiver=request.user) & Q(is_hidden_receiver=False)),
            id__lt=oldest_id
        ).exists()
    
    # Format messages for JSON response
    messages_data = []
    for msg in messages_list:
        messages_data.append({
            'id': msg.id,
            'content': msg.content,
            'is_sent': msg.sender == request.user,
            'time': msg.created_at.strftime('%I:%M %p'),
            'date': msg.created_at.strftime('%b %d, %Y'),
            'is_read': msg.is_read,
        })
    
    return JsonResponse({
        'messages': messages_data,
        'has_more': has_more,
        'oldest_id': oldest_id,
    })


@login_required
def send_message(request):
    if request.method == 'POST':
        receiver_id = request.POST.get('receiver_id')
        content = request.POST.get('content')
        if receiver_id and content:
            receiver = User.objects.get(id=receiver_id)
            msg = Message.objects.create(sender=request.user, receiver=receiver, content=content)
            return JsonResponse({
                'status': 'sent',
                'sender': request.user.username,
                'content': msg.content,
                'timestamp': msg.created_at.strftime('%H:%M')
            })
    return JsonResponse({'status': 'failed'})


from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Q, Count
from .models import Link, Message

@login_required
def messages_list_view(request):
    # Get all messages involving request.user where NOT hidden by request.user
    all_messages = Message.objects.filter(
        (Q(sender=request.user) & Q(is_hidden_sender=False)) |
        (Q(receiver=request.user) & Q(is_hidden_receiver=False))
    ).select_related('sender', 'receiver').order_by('-created_at')

    # Group by partner
    chat_partners = {}
    for msg in all_messages:
        partner = msg.receiver if msg.sender == request.user else msg.sender
        if partner.id not in chat_partners:
            chat_partners[partner.id] = {
                'user': partner,
                'last_message': msg,
                'unread_count': 0
            }

        # Increment unread count if this message is unread and from the partner
        if msg.sender == partner and not msg.is_read:
            chat_partners[partner.id]['unread_count'] += 1

    # Convert to list and sort by last_message.created_at desc
    chat_list = sorted(
        chat_partners.values(),
        key=lambda x: x['last_message'].created_at,
        reverse=True
    )

    return render(request, 'connection/messages.html', {'chat_users': chat_list})


@login_required
def delete_chat_view(request, user_id):
    partner = get_object_or_404(User, id=user_id)

    # Soft delete: Hide messages where user is sender
    Message.objects.filter(sender=request.user, receiver=partner).update(is_hidden_sender=True)

    # Soft delete: Hide messages where user is receiver
    Message.objects.filter(sender=partner, receiver=request.user).update(is_hidden_receiver=True)

    messages.success(request, f"Chat with {partner.username} hidden.")
    return redirect('connection:messages-list')


# LinkedIn-style contact discovery for web
@login_required
def contact_discovery_view(request):
    """
    Find people you know via phone numbers (LinkedIn-style discovery).
    """
    discovered_users = []
    error_message = None
    phone_numbers_input = ""
    
    if request.method == 'POST':
        phone_numbers_input = request.POST.get('phone_numbers', '').strip()
        
        if phone_numbers_input:
            # Split by newlines, commas, or spaces
            phone_list = re.split(r'[,\n\s]+', phone_numbers_input)
            phone_list = [p.strip() for p in phone_list if p.strip()]
            
            if len(phone_list) > 100:
                error_message = "Maximum 100 phone numbers allowed per search."
            else:
                # Normalize and search
                from accounts.models import Profile
                
                for phone_str in phone_list:
                    try:
                        # Normalize phone number
                        normalized = re.sub(r'[^\d+]', '', phone_str)
                        
                        # Ensure it has at least 8 digits
                        if len(normalized) < 8:
                            continue
                        
                        # Try exact match
                        profile = Profile.objects.filter(
                            phone=normalized,
                            phone_verified=True,
                            allow_contact_discovery=True
                        ).exclude(user=request.user).select_related('user').first()
                        
                        if profile:
                            # Check if already connected or request pending
                            existing_link = Link.objects.filter(
                                Q(sender=request.user, receiver=profile.user) |
                                Q(sender=profile.user, receiver=request.user)
                            ).first()
                            
                            discovered_users.append({
                                'user': profile.user,
                                'profile': profile,
                                'connection_status': existing_link.status if existing_link else None,
                            })
                        else:
                            # Try with different country code formats
                            if normalized.startswith('+'):
                                for code_len in range(1, 5):
                                    if len(normalized) > code_len + 1:
                                        potential_code = normalized[:code_len + 1]
                                        potential_number = normalized[code_len + 1:]
                                        
                                        profile = Profile.objects.filter(
                                            country_code=potential_code,
                                            phone_number=potential_number,
                                            phone_verified=True,
                                            allow_contact_discovery=True
                                        ).exclude(user=request.user).select_related('user').first()
                                        
                                        if profile:
                                            existing_link = Link.objects.filter(
                                                Q(sender=request.user, receiver=profile.user) |
                                                Q(sender=profile.user, receiver=request.user)
                                            ).first()
                                            
                                            discovered_users.append({
                                                'user': profile.user,
                                                'profile': profile,
                                                'connection_status': existing_link.status if existing_link else None,
                                            })
                                            break
                    except Exception as e:
                        continue
                
                # Remove duplicates
                seen_ids = set()
                unique_users = []
                for item in discovered_users:
                    if item['user'].id not in seen_ids:
                        seen_ids.add(item['user'].id)
                        unique_users.append(item)
                discovered_users = unique_users
                
                if discovered_users:
                    messages.success(request, f"Found {len(discovered_users)} people from your contacts!")
                else:
                    messages.info(request, "No users found with these phone numbers.")
    
    return render(request, 'connection/contact_discovery.html', {
        'discovered_users': discovered_users,
        'error_message': error_message,
        'phone_numbers_input': phone_numbers_input,
    })


# Add connection request sender view (if not exists)
@login_required
def send_request(request, username):
    """Send connection request to a user."""
    target_user = get_object_or_404(User, username=username)
    
    if target_user == request.user:
        messages.error(request, "You cannot connect with yourself.")
        return redirect('accounts:profile-view', username=username)
    
    # Check if link already exists
    existing_link = Link.objects.filter(
        Q(sender=request.user, receiver=target_user) |
        Q(sender=target_user, receiver=request.user)
    ).first()
    
    if existing_link:
        if existing_link.status == 'accepted':
            messages.info(request, f"You are already connected with {target_user.username}.")
        elif existing_link.status == 'pending':
            messages.info(request, "Connection request already sent.")
        else:
            messages.info(request, "Connection request already exists.")
    else:
        Link.objects.create(sender=request.user, receiver=target_user, status='pending')
        messages.success(request, f"Connection request sent to {target_user.username}!")
    
    return redirect(request.META.get('HTTP_REFERER', 'connection:search_users'))


# Add respond to request view if not exists
@login_required
def respond_to_request(request, username, action):
    """Accept or reject connection request."""
    sender = get_object_or_404(User, username=username)
    
    link = Link.objects.filter(
        sender=sender,
        receiver=request.user,
        status='pending'
    ).first()
    
    if not link:
        messages.error(request, "No pending request found.")
        return redirect('connection:search_users')
    
    if action == 'accept':
        link.status = 'accepted'
        link.save()
        messages.success(request, f"You are now connected with {sender.username}!")
    elif action == 'reject':
        link.delete()
        messages.info(request, "Connection request rejected.")
    else:
        messages.error(request, "Invalid action.")
    
    return redirect(request.META.get('HTTP_REFERER', 'connection:search_users'))


# View for connections list
@login_required
def connections_view(request):
    """View all connections."""
    # Get all accepted links where user is either sender or receiver
    links = Link.objects.filter(
        Q(sender=request.user, status='accepted') |
        Q(receiver=request.user, status='accepted')
    ).select_related('sender', 'receiver')
    
    # Build list of connected users
    connections = []
    for link in links:
        # If I'm the sender, the connection is the receiver, and vice versa
        other_user = link.receiver if link.sender == request.user else link.sender
        connections.append({
            'user': other_user,
            'link': link,
        })
    
    return render(request, 'connection/connections.html', {
        'connections': connections,
    })


# View for pending requests
@login_required
def pending_requests_view(request):
    """View pending connection requests."""
    # Incoming requests (received)
    incoming_requests = Link.objects.filter(
        receiver=request.user,
        status='pending'
    ).select_related('sender')
    
    # Outgoing requests (sent)
    outgoing_requests = Link.objects.filter(
        sender=request.user,
        status='pending'
    ).select_related('receiver')
    
    return render(request, 'connection/pending_requests.html', {
        'incoming_requests': incoming_requests,
        'outgoing_requests': outgoing_requests,
    })
