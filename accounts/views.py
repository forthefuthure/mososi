from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from . import models
from django.db.models import Q
from django.contrib import messages
from django.conf import settings
from datetime import date
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
import re
from .forms import RegistrationStep1Form, RegistrationStep2Form, create_user_and_profile, get_reserved_usernames
from chat.models import ChatMessage, MessageRequest


def register_view(request):
    """
    Backwards-compatible entry point. Redirects to step 1 of the new flow.
    """
    return redirect("accounts:register-step1")


def register_step1_view(request):
    """
    Step 1: Basic identity (first name, last name, birth date, country).
    """
    if request.user.is_authenticated:
        return redirect("profile-view", username=request.user.username)

    session_data = request.session.get("registration_step1", {})
    min_age = getattr(settings, "MINIMUM_REGISTRATION_AGE", 13)

    # Convert date string back to date object for initial data
    initial = {}
    if session_data:
        initial = session_data.copy()
        if 'birth_date' in initial and isinstance(initial['birth_date'], str):
            try:
                initial['birth_date'] = date.fromisoformat(initial['birth_date'])
            except (ValueError, TypeError):
                initial.pop('birth_date', None)

    if request.method == "POST":
        form = RegistrationStep1Form(request.POST)
        if form.is_valid():
            # Convert date object to string for session storage
            session_data = form.cleaned_data.copy()
            if 'birth_date' in session_data and isinstance(session_data['birth_date'], date):
                session_data['birth_date'] = session_data['birth_date'].isoformat()
            request.session["registration_step1"] = session_data
            return redirect("accounts:register-step2")
    else:
        form = RegistrationStep1Form(initial=initial)

    return render(request, "accounts/register_step1.html", {
        "form": form,
        "min_age": min_age,
        "today": date.today(),
    })


def register_step2_view(request):
    """
    Step 2: Account credentials (username, email, password).
    """
    if request.user.is_authenticated:
        return redirect("profile-view", username=request.user.username)

    step1_data = request.session.get("registration_step1")
    if not step1_data:
        return redirect("accounts:register-step1")

    # Process birth date from separate fields
    step1_data_processed = step1_data.copy()
    
    # birth_date should already be a date object from the form's clean() method
    # But if it's not there, try to reconstruct it from day/month/year
    if 'birth_date' not in step1_data_processed:
        birth_day = step1_data_processed.get('birth_day')
        birth_month = step1_data_processed.get('birth_month')
        birth_year = step1_data_processed.get('birth_year')
        
        if birth_day and birth_month and birth_year:
            try:
                step1_data_processed['birth_date'] = date(
                    int(birth_year), int(birth_month), int(birth_day)
                )
            except (ValueError, TypeError):
                request.session.pop("registration_step1", None)
                messages.error(request, "Invalid birth date. Please try again.")
                return redirect("accounts:register-step1")
        else:
            # Missing date components
            request.session.pop("registration_step1", None)
            messages.error(request, "Please complete your birth date.")
            return redirect("accounts:register-step1")

    if request.method == "POST":
        form = RegistrationStep2Form(request.POST)
        if form.is_valid():
            # Create user + profile
            user = create_user_and_profile(step1_data_processed, form.cleaned_data)
            # Clear session data for registration
            request.session.pop("registration_step1", None)
            messages.success(request, "Account created successfully! You can now log in.")
            return redirect("accounts:login-view")
    else:
        form = RegistrationStep2Form()

    return render(request, "accounts/register_step2.html", {"form": form})









@require_http_methods(["GET"])
def check_username_availability(request):
    """
    AJAX endpoint to check username availability in real-time.
    Returns JSON with availability status and validation messages.
    """
    username = request.GET.get('username', '').strip()
    
    if not username:
        return JsonResponse({
            'available': False,
            'message': 'Please enter a username',
            'valid': False
        })
    
    # Check length
    if len(username) < 3:
        return JsonResponse({
            'available': False,
            'message': 'Username must be at least 3 characters',
            'valid': False
        })
    
    if len(username) > 30:
        return JsonResponse({
            'available': False,
            'message': 'Username must be 30 characters or less',
            'valid': False
        })
    
    # Check for spaces
    if " " in username:
        return JsonResponse({
            'available': False,
            'message': 'Username cannot contain spaces',
            'valid': False
        })
    
    # Check format (letters, numbers, dot, dash, underscore only)
    if not re.match(r"^[a-zA-Z0-9._-]+$", username):
        return JsonResponse({
            'available': False,
            'message': 'Use only letters, numbers, dot, dash, underscore',
            'valid': False
        })
    
    # Check reserved usernames
    reserved = get_reserved_usernames()
    if username.lower() in reserved:
        return JsonResponse({
            'available': False,
            'message': 'This username is reserved',
            'valid': True
        })
    
    # Check if username already exists (case-insensitive)
    if User.objects.filter(username__iexact=username).exists():
        return JsonResponse({
            'available': False,
            'message': 'This username is already taken',
            'valid': True
        })
    
    # Username is available!
    return JsonResponse({
        'available': True,
        'message': 'Username is available',
        'valid': True
    })


def login_view(request):
    # Clear any lingering messages
    list(messages.get_messages(request))

    # Redirect if already logged in
    if request.user.is_authenticated:
        return redirect("profile-view", username=request.user.username)

    if request.method == "POST":
        username_or_email = request.POST.get("username_or_email")  # match your input name
        password = request.POST.get("password")

        # Check for empty fields first
        if not username_or_email:
            messages.error(request, "Username or email cannot be empty.")
            return redirect("accounts:login-view")

        if not password:
            messages.error(request, "Password cannot be empty.")
            return redirect("accounts:login-view")

        # Try authenticating as username first
        user = authenticate(request, username=username_or_email, password=password)

        # If username login fails, try email login
        if user is None:
            try:
                user_obj = User.objects.get(email=username_or_email)
                user = authenticate(request, username=user_obj.username, password=password)
            except User.DoesNotExist:
                user = None

        # If email login fails, try phone number
        if user is None:
            try:
                from .models import Profile
                
                # Normalize phone number
                normalized_phone = re.sub(r'[^\d+]', '', username_or_email)
                
                # Try to find profile with this phone
                profile = Profile.objects.filter(phone=normalized_phone).select_related('user').first()
                
                if profile:
                    user = authenticate(request, username=profile.user.username, password=password)
            except Exception:
                user = None

        # Check result
        if user is not None:
            login(request, user)
            return redirect("profile-view", username=user.username)
        else:
            messages.error(request, "Invalid credentials. Please check your username/email/phone and password.")
            return redirect("accounts:login-view")

    # GET request
    return render(request, "accounts/login.html")


def terms_of_service_view(request):
    """Display the active Terms of Service."""
    terms = models.TermsOfService.get_active()
    if not terms:
        messages.warning(request, "Terms of Service are not yet available.")
        return redirect("accounts:login-view")
    
    context = {
        'terms': terms,
        'title': terms.title,
    }
    return render(request, "accounts/terms_of_service.html", context)


def privacy_policy_view(request):
    """Display the active Privacy Policy."""
    policy = models.PrivacyPolicy.get_active()
    if not policy:
        messages.warning(request, "Privacy Policy is not yet available.")
        return redirect("accounts:login-view")
    
    context = {
        'policy': policy,
        'title': policy.title,
    }
    return render(request, "accounts/privacy_policy.html", context)







@login_required(login_url="accounts:login-view")
def logout_view(request):
    logout(request)
    # Clear any lingering messages
    list(messages.get_messages(request))  # iterate to clear
    return redirect("accounts:login-view")


from connection.models import Follow
from normal_feed.models import NormalPost

from django.shortcuts import render, get_object_or_404
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from .models import Profile

@login_required(login_url="accounts:login-view")
def my_profile_view(request):
    """View for /profile/ - shows current user's own profile without redirect."""
    target_user = request.user
    user_profile = get_object_or_404(Profile, user=target_user)
    
    # Get followers and following using Follow model
    followers = User.objects.filter(following__following=target_user)
    following = User.objects.filter(followers__follower=target_user)
    
    # Get counts
    followers_count = followers.count()
    following_count = following.count()
    
    # People You May Know logic - only for authenticated users
    people_you_may_know = []
    # exclude logged-in user and already followed users
    following_ids = list(Follow.objects.filter(follower=request.user).values_list('following_id', flat=True))
    following_ids.append(request.user.id)
    people_you_may_know = User.objects.exclude(id__in=following_ids)[:10]
    
    # Get user's posts from NORMAL FEED (user sees all their own posts)
    user_posts = NormalPost.objects.filter(author=target_user).order_by('-created_at')
    
    context = {
        'target_user': target_user,
        'user_profile': user_profile,
        'followers': followers,
        'following': following,
        'followers_count': followers_count,
        'following_count': following_count,
        'people_you_may_know': people_you_may_know,
        'is_following': False,  # Can't follow yourself
        'posts': user_posts,
        'is_my_profile': True,  # Flag to indicate this is the user's own profile
    }
    return render(request, 'accounts/profile.html', context)


def profile_view(request, username):
    """View for /@username/ - shows any user's profile."""
    target_user = get_object_or_404(User, username=username)
    user_profile = get_object_or_404(Profile, user=target_user)

    # Get followers and following using Follow model
    followers = User.objects.filter(following__following=target_user)
    following = User.objects.filter(followers__follower=target_user)
    
    # Get counts
    followers_count = followers.count()
    following_count = following.count()

    # Determine follow status between logged-in user and target_user
    is_following = False
    if request.user.is_authenticated and request.user != target_user:
        is_following = Follow.objects.filter(follower=request.user, following=target_user).exists()

    # People You May Know logic - only for authenticated users
    people_you_may_know = []
    if request.user.is_authenticated:
        # exclude logged-in user, current profile, and already followed users
        following_ids = list(Follow.objects.filter(follower=request.user).values_list('following_id', flat=True))
        following_ids.extend([request.user.id, target_user.id])
        people_you_may_know = User.objects.exclude(id__in=following_ids)[:10]
    
    # Get user's posts from NORMAL FEED (respect visibility)
    if request.user == target_user:
        # User sees all their own posts
        user_posts = NormalPost.objects.filter(author=target_user).order_by('-created_at')
    else:
        # Others see only public posts
        user_posts = NormalPost.objects.filter(author=target_user, visibility='public').order_by('-created_at')

    # Check messaging permissions
    can_message = False
    needs_request = False
    has_pending_request = False
    has_incoming_request = False
    
    if request.user.is_authenticated and request.user != target_user:
        # Check if there's an accepted message request in either direction
        has_accepted_request = MessageRequest.objects.filter(
            (Q(sender=request.user, receiver=target_user) | 
             Q(sender=target_user, receiver=request.user)),
            status='accepted'
        ).exists()
        
        # Check if there's an existing conversation
        has_conversation = ChatMessage.objects.filter(
            Q(sender=request.user, receiver=target_user) |
            Q(sender=target_user, receiver=request.user)
        ).exists()
        
        can_message = has_accepted_request or has_conversation
        
        # Check if receiver accepts message requests
        if not can_message:
            # Check if current user sent a request to target (pending)
            pending_request_sent = MessageRequest.objects.filter(
                sender=request.user,
                receiver=target_user,
                status='pending'
            ).first()
            
            # Check if target sent a request to current user (incoming)
            pending_request_received = MessageRequest.objects.filter(
                sender=target_user,
                receiver=request.user,
                status='pending'
            ).first()
            
            if pending_request_sent:
                has_pending_request = True
            elif pending_request_received:
                has_incoming_request = True
            elif user_profile.accept_message_requests:
                needs_request = True

    context = {
        'target_user': target_user,
        'user_profile': user_profile,
        'followers': followers,
        'following': following,
        'followers_count': followers_count,
        'following_count': following_count,
        'people_you_may_know': people_you_may_know,
        'is_following': is_following,
        'posts': user_posts,
        'can_message': can_message,
        'needs_request': needs_request,
        'has_pending_request': has_pending_request,
        'has_incoming_request': has_incoming_request,
    }
    return render(request, 'accounts/profile.html', context)






# def sample_view(request):
#     return render(request,"home.html")
# Create your views here.




@login_required(login_url="accounts:login-view")
def edit_profile_view(request):
    user = request.user
    profile = user.profile

    if request.method == "POST":
        field_errors = {}

        # Collect form data
        first_name = request.POST.get("first_name", "").strip()
        last_name = request.POST.get("last_name", "").strip()
        email = request.POST.get("email", "").strip()
        gender = request.POST.get("gender")
        bios = request.POST.get("bios", "").strip()
        location = request.POST.get("location", "").strip()
        occupation = request.POST.get("occupation", "").strip()
        birth_date = request.POST.get("birth_date", None)
        website = request.POST.get("website", "").strip()
        phone = request.POST.get("phone", "").strip()
        website_name = request.POST.get("website_name", "").strip()
        profile_picture_media_id = request.POST.get("profile_picture_media_id", "").strip()
        cover_photo_media_id = request.POST.get("cover_photo_media_id", "").strip()
        
        # Debug logging
        import logging
        logger = logging.getLogger(__name__)
        logger.info(f"Edit profile submitted. Profile media ID: {profile_picture_media_id}, Cover media ID: {cover_photo_media_id}")
        logger.info(f"POST data keys: {list(request.POST.keys())}")

        # Validate email uniqueness
        if email and User.objects.filter(email=email).exclude(pk=user.pk).exists():
            field_errors['email'] = "This email is already in use."

        # Validate first and last name
        if not first_name:
            field_errors['first_name'] = "Please enter your first name."
        if not last_name:
            field_errors['last_name'] = "Please enter your last name."

        # If errors exist, render form with errors
        if field_errors:
            for msg in field_errors.values():
                messages.error(request, msg)
            return render(request, "accounts/edit_profile.html", {
                "user": user,
                "profile": profile,
                "data": request.POST  # preserve entered data
            })

        # Update built-in user info
        user.first_name = first_name
        user.last_name = last_name
        user.email = email
        user.save()
        

        # Update profile info
        profile.gender = gender
        profile.bios = bios
        profile.location = location
        profile.occupation = occupation
        profile.website = website
        profile.website_name = website_name
        profile.phone = phone
        if birth_date:
            profile.birth_date = birth_date
        
        # Handle Cloudinary profile picture and cover photo
        from media_storage.models import CloudinaryMedia, UserMediaProfile
        
        # Get or create UserMediaProfile
        media_profile, created = UserMediaProfile.objects.get_or_create(user=user)
        
        # Handle profile picture
        if profile_picture_media_id:
            try:
                cloudinary_profile_pic = CloudinaryMedia.objects.get(
                    id=profile_picture_media_id,
                    uploaded_by=user
                )
                # Delete old profile picture if exists
                if media_profile.profile_picture:
                    old_media = media_profile.profile_picture
                    media_profile.profile_picture = cloudinary_profile_pic
                    media_profile.save()
                    old_media.delete()
                else:
                    media_profile.profile_picture = cloudinary_profile_pic
                    media_profile.save()
            except CloudinaryMedia.DoesNotExist:
                pass
        
        # Handle cover photo
        if cover_photo_media_id:
            try:
                cloudinary_cover = CloudinaryMedia.objects.get(
                    id=cover_photo_media_id,
                    uploaded_by=user
                )
                # Delete old cover photo if exists
                if media_profile.cover_photo:
                    old_media = media_profile.cover_photo
                    media_profile.cover_photo = cloudinary_cover
                    media_profile.save()
                    old_media.delete()
                else:
                    media_profile.cover_photo = cloudinary_cover
                    media_profile.save()
            except CloudinaryMedia.DoesNotExist:
                pass
        
        # Handle accept_message_requests checkbox (checkbox only sends value when checked)
        accept_message_requests = request.POST.get("accept_message_requests")
        profile.accept_message_requests = accept_message_requests == "on"
        
        profile.save()
        
        # Debug logging - confirm media was saved
        logger.info(f"Profile saved successfully. Media profile: {media_profile}")
        logger.info(f"Profile picture set: {media_profile.profile_picture is not None}")
        logger.info(f"Cover photo set: {media_profile.cover_photo is not None}")

        messages.success(request, "✅ Your profile has been updated successfully!")
        return redirect("profile-view", username=user.username)

    # GET request
    return render(request, "accounts/edit_profile.html", {
        "user": user,
        "profile": profile
    })



from django.shortcuts import redirect, render



def splash_view(request):
    if request.user.is_authenticated:
        return redirect('normal_feed:feed')  # logged-in users go to normal feed
    return render(request, "splash.html")



# accounts/views.py
from django.shortcuts import render

def custom_404_view(request, exception):
    return render(request, "404.html", status=404)




from django.core.paginator import Paginator
from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from connection.models import Link
from django.contrib.auth.models import User

from django.http import JsonResponse
from django.urls import reverse

# accounts/views.py
def get_mutual_friends_count(user1, user2):
    """Helper to calculate mutual friend count between two users."""
    # Get user1's friends
    user1_friends = User.objects.filter(
        Q(received_links__sender=user1, received_links__status="accepted") |
        Q(sent_links__receiver=user1, sent_links__status="accepted")
    ).values_list('id', flat=True)

    # Get user2's friends
    user2_friends = User.objects.filter(
        Q(received_links__sender=user2, received_links__status="accepted") |
        Q(sent_links__receiver=user2, sent_links__status="accepted")
    ).values_list('id', flat=True)

    # Calculate intersection
    mutual_count = len(set(user1_friends).intersection(set(user2_friends)))
    return mutual_count

@login_required
def load_linked_friends(request, username):
    page = int(request.GET.get("page", 1))
    target_user = get_object_or_404(User, username=username)

    # Get users that target_user is following (using Follow model)
    following_users = User.objects.filter(
        followers__follower=target_user
    ).distinct().order_by('username')

    paginator = Paginator(following_users, 10)
    page_obj = paginator.get_page(page)

    data = []
    for friend in page_obj:
        # Use the Cloudinary-compatible method
        try:
            profile_pic = friend.profile.get_profile_picture_url()
        except Profile.DoesNotExist:
            profile_pic = '/static/images/default-avatar.png'
        
        # Calculate mutuals with the *logged-in user* (request.user)
        mutual_count = get_mutual_friends_count(request.user, friend)

        data.append({
            'username': friend.username,
            'full_name': friend.get_full_name() or friend.username,
            'profile_picture': profile_pic,
            'profile_url': reverse('profile-view', args=[friend.username]),
            'chat_url': reverse('connection:chat', args=[friend.username]),
            'mutual_count': mutual_count
        })

    return JsonResponse({
        'friends': data,
        'has_next': page_obj.has_next(),
        'next_page_number': page_obj.next_page_number() if page_obj.has_next() else None
    })


@login_required
def load_people_you_may_know(request):
    """AJAX: Load paginated suggestions with randomization"""
    page = int(request.GET.get("page", 1))
    user = request.user

    # Get IDs of all users the current user is following
    following_ids = list(Follow.objects.filter(
        follower=user
    ).values_list("following_id", flat=True))
    
    # Exclude self and already followed users
    excluded_ids = following_ids + [user.id]

    # Efficient random sampling (replaces slow order_by('?'))
    from socialnet.utils import get_random_sample
    base_queryset = User.objects.exclude(id__in=excluded_ids).select_related('profile')
    people_you_may_know = get_random_sample(base_queryset, 100, ['profile'])

    paginator = Paginator(people_you_may_know, 10)
    page_obj = paginator.get_page(page)

    # Batch calculate mutual friends (avoids N+1 queries)
    from socialnet.utils import batch_get_mutual_friends_count
    user_ids = [u.id for u in page_obj]
    mutual_counts = batch_get_mutual_friends_count(user, user_ids)

    data = []
    for suggested in page_obj:
        # Use the Cloudinary-compatible method
        try:
            profile_pic = suggested.profile.get_profile_picture_url()
        except Profile.DoesNotExist:
            profile_pic = '/static/images/default-avatar.png'
        
        # Get pre-calculated mutual count
        mutual_count = mutual_counts.get(suggested.id, 0)

        data.append({
            'id': suggested.id,
            'username': suggested.username,
            'full_name': suggested.get_full_name() or suggested.username,
            'profile_picture': profile_pic,
            'profile_url': reverse('profile-view', args=[suggested.username]),
            'follow_url': reverse('connection:follow_user', args=[suggested.id]),
            'mutual_count': mutual_count
        })

    return JsonResponse({
        'suggestions': data,
        'has_next': page_obj.has_next(),
        'next_page_number': page_obj.next_page_number() if page_obj.has_next() else None
    })

# =============================================================================
# HEALTH CHECK VIEW
# =============================================================================

from django.http import JsonResponse
from django.db import connections
from django.core.cache import cache
from django.conf import settings

def health_check(request):
    """
    Health check endpoint to verify PostgreSQL and Redis are working.
    Accessible at /health/
    """
    status = {
        'status': 'healthy',
        'services': {}
    }
    
    # Check PostgreSQL
    try:
        with connections['default'].cursor() as cursor:
            cursor.execute("SELECT version(), COUNT(*) FROM auth_user;")
            version, user_count = cursor.fetchone()
            status['services']['postgresql'] = {
                'status': 'connected',
                'version': version.split()[1] if version else 'unknown',
                'users_in_db': user_count
            }
    except Exception as e:
        status['services']['postgresql'] = {
            'status': 'error',
            'error': str(e)
        }
        status['status'] = 'unhealthy'
    
    # Check Redis
    try:
        cache.set('health_check', 'OK', timeout=10)
        redis_value = cache.get('health_check')
        if redis_value == 'OK':
            status['services']['redis'] = {
                'status': 'connected',
                'test': 'passed'
            }
        else:
            status['services']['redis'] = {
                'status': 'warning',
                'message': 'Cache value mismatch'
            }
    except Exception as e:
        status['services']['redis'] = {
            'status': 'error',
            'error': str(e)
        }
        status['status'] = 'unhealthy'
    
    # Check Channel Layers (Redis for WebSockets)
    try:
        channel_backend = settings.CHANNEL_LAYERS['default']['BACKEND']
        status['services']['channel_layers'] = {
            'status': 'configured',
            'backend': channel_backend.split('.')[-1] if '.' in channel_backend else channel_backend
        }
    except Exception as e:
        status['services']['channel_layers'] = {
            'status': 'error',
            'error': str(e)
        }
    
    # Overall status code
    http_status = 200 if status['status'] == 'healthy' else 503
    
    return JsonResponse(status, status=http_status)
