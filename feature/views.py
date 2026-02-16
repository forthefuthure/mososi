"""
Feature Phone Views - EXPANDED
Complete digital inclusion support
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q, Count
from django.contrib.auth.models import User
from django.views.decorators.http import require_http_methods, require_POST

# Import models from other apps
from normal_feed.models import NormalPost, Comment, Reaction
from chat.models import ChatMessage, MessageRequest
from accounts.models import Profile
from business_feed.models import BusinessPost
from learn_feed.models import KnowledgePost, Answer
from connection.models import Follow

# Constants
POSTS_PER_PAGE = 3
CHATS_PER_PAGE = 5
MESSAGES_PER_PAGE = 4
BUSINESS_PER_PAGE = 3
QUESTIONS_PER_PAGE = 3
AUTO_REFRESH_SECONDS = 60


def login_view(request):
    """Simplified login for feature phones."""
    if request.user.is_authenticated:
        return redirect('feature:feed')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        
        if user:
            login(request, user)
            next_url = request.POST.get('next', 'feature:feed')
            return redirect(next_url)
        else:
            messages.error(request, 'Invalid username or password.')
    
    return render(request, 'feature/auth/login.html', {
        'next': request.GET.get('next', ''),
    })


def register_view(request):
    """Simplified registration for feature phones."""
    if request.user.is_authenticated:
        return redirect('feature:feed')
    
    if request.method == 'POST':
        username = request.POST.get('username', '').lower().strip()
        email = request.POST.get('email', '').lower().strip()
        password1 = request.POST.get('password1')
        password2 = request.POST.get('password2')
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        
        # Validation
        errors = []
        if not username:
            errors.append('Username is required.')
        elif len(username) < 3:
            errors.append('Username must be at least 3 characters.')
        elif User.objects.filter(username=username).exists():
            errors.append('Username already taken.')
        
        if not email:
            errors.append('Email is required.')
        elif User.objects.filter(email=email).exists():
            errors.append('Email already registered.')
        
        if password1 != password2:
            errors.append('Passwords do not match.')
        elif len(password1) < 8:
            errors.append('Password must be at least 8 characters.')
        
        if not first_name:
            errors.append('First name is required.')
        
        if errors:
            for error in errors:
                messages.error(request, error)
            return render(request, 'feature/auth/register.html', {
                'username': username,
                'email': email,
                'first_name': first_name,
                'last_name': last_name,
            })
        
        # Create user
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password1,
            first_name=first_name,
            last_name=last_name
        )
        
        # Create profile
        Profile.objects.create(user=user)
        
        # Log them in
        login(request, user)
        messages.success(request, 'Welcome to Mososi! Your account has been created.')
        return redirect('feature:feed')
    
    return render(request, 'feature/auth/register.html')


def logout_view(request):
    """Simple logout."""
    logout(request)
    return redirect('feature:login')


@login_required
def feed_view(request, page=1):
    """Text-only feed with pagination."""
    posts = NormalPost.objects.filter(
        visibility='public'
    ).select_related('author').annotate(
        comment_count=Count('comments'),
        like_count=Count('likes')
    ).order_by('-created_at')
    
    paginator = Paginator(posts, POSTS_PER_PAGE)
    page_obj = paginator.get_page(page)
    
    # Count unread messages for badge
    unread_messages = ChatMessage.objects.filter(
        receiver=request.user,
        is_read=False
    ).count()
    
    return render(request, 'feature/feed/feed.html', {
        'posts': page_obj,
        'page': page,
        'has_next': page_obj.has_next(),
        'has_previous': page_obj.has_previous(),
        'unread_messages': unread_messages,
        'auto_refresh': request.session.get('auto_refresh', True),
        'refresh_interval': AUTO_REFRESH_SECONDS,
    })


@login_required
def post_detail_view(request, post_uuid):
    """Simplified post detail with comments."""
    post = get_object_or_404(
        NormalPost.objects.select_related('author').annotate(
            comment_count=Count('comments'),
            like_count=Count('likes')
        ),
        uuid=post_uuid
    )
    
    comments = post.comments.filter(parent=None).select_related('author')[:10]
    
    # Check if user liked this post
    is_liked = post.likes.filter(id=request.user.id).exists()
    
    return render(request, 'feature/feed/post_detail.html', {
        'post': post,
        'comments': comments,
        'is_liked': is_liked,
    })


@login_required
def create_post_view(request):
    """Create text-only post."""
    if request.method == 'POST':
        content = request.POST.get('content', '').strip()
        
        if content:
            NormalPost.objects.create(
                author=request.user,
                content=content,
                visibility='public'
            )
            messages.success(request, 'Your post has been created!')
            return redirect('feature:feed')
        else:
            messages.error(request, 'Please write something before posting.')
    
    return render(request, 'feature/feed/create_post.html')


@login_required
def edit_post_view(request, post_uuid):
    """Edit existing post."""
    post = get_object_or_404(NormalPost, uuid=post_uuid, author=request.user)
    
    if request.method == 'POST':
        content = request.POST.get('content', '').strip()
        if content:
            post.content = content
            post.save()
            messages.success(request, 'Post updated successfully!')
            return redirect('feature:post_detail', post_uuid=post.uuid)
        else:
            messages.error(request, 'Post content cannot be empty.')
    
    return render(request, 'feature/feed/edit_post.html', {
        'post': post,
    })


@login_required
def delete_post_view(request, post_uuid):
    """Delete own post."""
    post = get_object_or_404(NormalPost, uuid=post_uuid, author=request.user)
    
    if request.method == 'POST':
        post.delete()
        messages.success(request, 'Post deleted.')
        return redirect('feature:feed')
    
    return render(request, 'feature/feed/delete_post.html', {
        'post': post,
    })


@login_required
def toggle_like_view(request, post_uuid):
    """Toggle like on post."""
    post = get_object_or_404(NormalPost, uuid=post_uuid)
    
    if request.user in post.likes.all():
        post.likes.remove(request.user)
    else:
        post.likes.add(request.user)
    
    return redirect(request.META.get('HTTP_REFERER', 'feature:feed'))


@login_required
def add_comment_view(request, post_uuid):
    """Add comment to post."""
    post = get_object_or_404(NormalPost, uuid=post_uuid)
    
    if request.method == 'POST':
        text = request.POST.get('text', '').strip()
        if text:
            Comment.objects.create(
                post=post,
                author=request.user,
                text=text
            )
            messages.success(request, 'Comment added!')
    
    return redirect('feature:post_detail', post_uuid=post_uuid)


@login_required
def delete_comment_view(request, comment_uuid):
    """Delete own comment."""
    comment = get_object_or_404(Comment, uuid=comment_uuid, author=request.user)
    post_uuid = comment.post.uuid
    comment.delete()
    messages.success(request, 'Comment deleted.')
    return redirect('feature:post_detail', post_uuid=post_uuid)


# ===== BUSINESS FEED (Text-Only) =====

@login_required
def business_feed_view(request, page=1):
    """Text-only business feed."""
    posts = BusinessPost.objects.select_related('author').order_by('-created_at')
    
    paginator = Paginator(posts, BUSINESS_PER_PAGE)
    page_obj = paginator.get_page(page)
    
    return render(request, 'feature/business/feed.html', {
        'posts': page_obj,
        'page': page,
        'has_next': page_obj.has_next(),
        'has_previous': page_obj.has_previous(),
    })


@login_required
def business_post_detail_view(request, post_uuid):
    """View business post details."""
    post = get_object_or_404(BusinessPost, uuid=post_uuid)
    return render(request, 'feature/business/post_detail.html', {
        'post': post,
    })


@login_required
def create_business_post_view(request):
    """Create business opportunity post."""
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        description = request.POST.get('description', '').strip()
        opportunity_type = request.POST.get('type', 'partnership')
        
        if title and description:
            BusinessPost.objects.create(
                author=request.user,
                title=title,
                description=description,
                opportunity_type=opportunity_type
            )
            messages.success(request, 'Business post created!')
            return redirect('feature:business_feed')
        else:
            messages.error(request, 'Title and description are required.')
    
    return render(request, 'feature/business/create_post.html')


# ===== LEARN FEED (Text-Only Q&A) =====

@login_required
def learn_feed_view(request, page=1):
    """Text-only knowledge sharing feed."""
    questions = KnowledgePost.objects.select_related('author').annotate(
        answer_count=Count('answers')
    ).order_by('-created_at')
    
    paginator = Paginator(questions, QUESTIONS_PER_PAGE)
    page_obj = paginator.get_page(page)
    
    return render(request, 'feature/learn/feed.html', {
        'questions': page_obj,
        'page': page,
        'has_next': page_obj.has_next(),
        'has_previous': page_obj.has_previous(),
    })


@login_required
def question_detail_view(request, question_uuid):
    """View question and answers."""
    question = get_object_or_404(
        KnowledgePost.objects.select_related('author').annotate(
            answer_count=Count('answers')
        ),
        uuid=question_uuid
    )
    
    answers = question.answers.select_related('author').order_by('-is_correct', '-created_at')
    
    return render(request, 'feature/learn/question_detail.html', {
        'question': question,
        'answers': answers,
    })


@login_required
def create_question_view(request):
    """Ask a question."""
    if request.method == 'POST':
        question_text = request.POST.get('question', '').strip()
        context = request.POST.get('context', '').strip()
        topic = request.POST.get('topic', 'general')
        
        if question_text:
            KnowledgePost.objects.create(
                author=request.user,
                question=question_text,
                context_details=context,
                topic=topic
            )
            messages.success(request, 'Your question has been posted!')
            return redirect('feature:learn_feed')
        else:
            messages.error(request, 'Please enter a question.')
    
    return render(request, 'feature/learn/create_question.html')


@login_required
def answer_question_view(request, question_uuid):
    """Answer a question."""
    question = get_object_or_404(KnowledgePost, uuid=question_uuid)
    
    if request.method == 'POST':
        answer_text = request.POST.get('answer', '').strip()
        
        if answer_text:
            Answer.objects.create(
                question=question,
                author=request.user,
                content=answer_text
            )
            messages.success(request, 'Your answer has been posted!')
    
    return redirect('feature:question_detail', question_uuid=question_uuid)


# ===== CHAT (Enhanced) =====

@login_required
def chat_list_view(request):
    """List of recent conversations."""
    # Get all users the current user has chatted with
    sent_to = ChatMessage.objects.filter(
        sender=request.user
    ).values('receiver').distinct()
    
    received_from = ChatMessage.objects.filter(
        receiver=request.user
    ).values('sender').distinct()
    
    chat_users = User.objects.filter(
        Q(id__in=sent_to) | Q(id__in=received_from)
    ).exclude(id=request.user.id)
    
    # Get last message and unread count for each
    chats = []
    for user in chat_users[:CHATS_PER_PAGE]:
        last_message = ChatMessage.objects.filter(
            Q(sender=request.user, receiver=user) |
            Q(sender=user, receiver=request.user)
        ).order_by('-created_at').first()
        
        unread = ChatMessage.objects.filter(
            sender=user,
            receiver=request.user,
            is_read=False
        ).count()
        
        chats.append({
            'user': user,
            'last_message': last_message,
            'unread': unread,
        })
    
    # Sort by most recent message
    chats.sort(key=lambda x: x['last_message'].created_at if x['last_message'] else x['user'].date_joined, reverse=True)
    
    return render(request, 'feature/chat/chat_list.html', {
        'chats': chats,
    })


@login_required
def chat_room_view(request, username):
    """Chat room with specific user."""
    chat_user = get_object_or_404(User, username=username)
    
    # Mark messages as read
    ChatMessage.objects.filter(
        sender=chat_user,
        receiver=request.user,
        is_read=False
    ).update(is_read=True)
    
    # Get recent messages
    messages_qs = ChatMessage.objects.filter(
        Q(sender=request.user, receiver=chat_user) |
        Q(sender=chat_user, receiver=request.user)
    ).order_by('-created_at')[:MESSAGES_PER_PAGE]
    
    messages_list = list(reversed(messages_qs))
    
    return render(request, 'feature/chat/chat_room.html', {
        'chat_user': chat_user,
        'chat_messages': messages_list,
        'auto_refresh': request.session.get('auto_refresh', True),
        'refresh_interval': AUTO_REFRESH_SECONDS,
    })


@login_required
def send_message_view(request, username):
    """Send a message (POST only)."""
    if request.method == 'POST':
        chat_user = get_object_or_404(User, username=username)
        content = request.POST.get('message', '').strip()
        
        if content:
            ChatMessage.objects.create(
                sender=request.user,
                receiver=chat_user,
                content=content
            )
    
    return redirect('feature:chat_room', username=username)


# ===== PROFILE & CONNECTIONS =====

@login_required
def my_profile_view(request):
    """View own profile."""
    return profile_view(request, request.user.username)


@login_required
def profile_view(request, username):
    """View any user profile."""
    user = get_object_or_404(User, username=username)
    
    # Get user's posts
    posts = NormalPost.objects.filter(
        author=user,
        visibility='public'
    ).order_by('-created_at')[:5]
    
    # Get follower counts
    followers_count = Follow.objects.filter(following=user).count()
    following_count = Follow.objects.filter(follower=user).count()
    
    # Check if current user follows this user
    is_following = Follow.objects.filter(
        follower=request.user,
        following=user
    ).exists() if request.user != user else False
    
    return render(request, 'feature/profile/profile.html', {
        'profile_user': user,
        'posts': posts,
        'followers_count': followers_count,
        'following_count': following_count,
        'is_own_profile': user == request.user,
        'is_following': is_following,
    })


@login_required
def edit_profile_view(request):
    """Edit own profile."""
    profile = request.user.profile
    
    if request.method == 'POST':
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        bio = request.POST.get('bio', '').strip()
        location = request.POST.get('location', '').strip()
        
        # Update user
        request.user.first_name = first_name
        request.user.last_name = last_name
        request.user.save()
        
        # Update profile
        profile.bios = bio
        profile.location = location
        
        # Handle profile picture upload - upload to Cloudinary like normal posts
        if 'profile_picture' in request.FILES:
            profile_picture_file = request.FILES['profile_picture']
            # Validate file type
            if not profile_picture_file.content_type.startswith('image/'):
                messages.error(request, 'Please upload a valid image file (jpg, png, gif).')
                return render(request, 'feature/profile/edit_profile.html', {
                    'profile': profile,
                })
            # Validate file size (max 5MB for feature phones)
            if profile_picture_file.size > 5 * 1024 * 1024:
                messages.error(request, 'Image too large. Maximum size is 5MB.')
                return render(request, 'feature/profile/edit_profile.html', {
                    'profile': profile,
                })
            
            # Upload to Cloudinary and create CloudinaryMedia record
            try:
                from media_storage.models import CloudinaryMedia, UserMediaProfile
                import cloudinary
                import cloudinary.uploader
                
                # Upload to Cloudinary
                upload_result = cloudinary.uploader.upload(
                    profile_picture_file,
                    folder=f'profile_pictures/{request.user.id}',
                    resource_type='image'
                )
                
                # Create CloudinaryMedia record
                cloudinary_media = CloudinaryMedia.objects.create(
                    public_id=upload_result['public_id'],
                    secure_url=upload_result['secure_url'],
                    resource_type=upload_result.get('resource_type', 'image'),
                    format=upload_result.get('format', ''),
                    width=upload_result.get('width'),
                    height=upload_result.get('height'),
                    bytes=upload_result.get('bytes'),
                    folder=upload_result.get('folder', ''),
                    version=str(upload_result.get('version', '')),
                    uploaded_by=request.user,
                    purpose='profile_picture'
                )
                
                # Update UserMediaProfile
                media_profile, created = UserMediaProfile.objects.get_or_create(user=request.user)
                
                # Delete old profile picture if exists
                if media_profile.profile_picture:
                    old_media = media_profile.profile_picture
                    media_profile.profile_picture = cloudinary_media
                    media_profile.save()
                    old_media.delete()  # Also deletes from Cloudinary
                else:
                    media_profile.profile_picture = cloudinary_media
                    media_profile.save()
                    
            except Exception as e:
                messages.error(request, f'Failed to upload image: {str(e)}')
                return render(request, 'feature/profile/edit_profile.html', {
                    'profile': profile,
                })
        
        profile.save()
        
        messages.success(request, 'Profile updated successfully!')
        return redirect('feature:my_profile')
    
    return render(request, 'feature/profile/edit_profile.html', {
        'profile': profile,
    })


@login_required
def toggle_follow_view(request, username):
    """Follow or unfollow a user."""
    user_to_follow = get_object_or_404(User, username=username)
    
    if request.user == user_to_follow:
        messages.error(request, 'You cannot follow yourself.')
        return redirect('feature:profile', username=username)
    
    follow_obj = Follow.objects.filter(
        follower=request.user,
        following=user_to_follow
    ).first()
    
    if follow_obj:
        follow_obj.delete()
        messages.success(request, f'Unfollowed {user_to_follow.username}')
    else:
        Follow.objects.create(
            follower=request.user,
            following=user_to_follow
        )
        messages.success(request, f'Following {user_to_follow.username}')
    
    return redirect(request.META.get('HTTP_REFERER', 'feature:feed'))


@login_required
def followers_list_view(request, username):
    """List followers of a user."""
    user = get_object_or_404(User, username=username)
    followers = Follow.objects.filter(following=user).select_related('follower')
    
    return render(request, 'feature/profile/followers.html', {
        'profile_user': user,
        'followers': followers,
    })


@login_required
def following_list_view(request, username):
    """List users that a user follows."""
    user = get_object_or_404(User, username=username)
    following = Follow.objects.filter(follower=user).select_related('following')
    
    return render(request, 'feature/profile/following.html', {
        'profile_user': user,
        'following': following,
    })


# ===== SEARCH =====

@login_required
def search_view(request):
    """Search for users and content."""
    query = request.GET.get('q', '').strip()
    results = []
    
    if query:
        # Search users
        users = User.objects.filter(
            Q(username__icontains=query) |
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query)
        )[:10]
        
        # Search posts
        posts = NormalPost.objects.filter(
            content__icontains=query,
            visibility='public'
        )[:10]
        
        results = {
            'users': users,
            'posts': posts,
        }
    
    return render(request, 'feature/search/search.html', {
        'query': query,
        'results': results,
    })


# ===== SETTINGS =====

@login_required
def toggle_refresh_view(request):
    """Toggle auto-refresh on/off."""
    current = request.session.get('auto_refresh', True)
    request.session['auto_refresh'] = not current
    
    status = 'ON' if not current else 'OFF'
    messages.success(request, f'Auto-refresh is now {status}')
    
    return redirect(request.META.get('HTTP_REFERER', 'feature:feed'))


@login_required
def settings_view(request):
    """Feature phone settings."""
    return render(request, 'feature/settings/settings.html', {
        'auto_refresh': request.session.get('auto_refresh', True),
    })
