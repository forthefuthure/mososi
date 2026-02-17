from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.decorators import api_view, permission_classes
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404
from django.conf import settings
from django.utils import timezone
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.pagination import PageNumberPagination
from django.db.models import Q

from .models import Profile
from .serializers import (
    UserSerializer, ProfileSerializer, PublicProfileSerializer,
    RegisterStep1Serializer, RegisterStep2Serializer, LoginSerializer,
    PasswordChangeSerializer, ProfileUpdateSerializer
)
from .forms import create_user_and_profile, get_reserved_usernames
import re


class StandardResultsSetPagination(PageNumberPagination):
    """Standard pagination for list views."""
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


# ==================== AUTHENTICATION ====================

class RegisterStep1APIView(APIView):
    """
    Step 1: Register basic identity information.
    Stores data in session for step 2.
    """
    permission_classes = (permissions.AllowAny,)
    
    def post(self, request):
        serializer = RegisterStep1Serializer(data=request.data)
        if serializer.is_valid():
            # Store in session
            request.session['registration_step1'] = serializer.validated_data
            return Response({
                'success': True,
                'message': 'Step 1 completed. Proceed to step 2.',
                'data': serializer.validated_data
            }, status=status.HTTP_200_OK)
        return Response({
            'success': False,
            'errors': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)


class RegisterStep2APIView(APIView):
    """
    Step 2: Complete registration with credentials.
    Creates user and profile.
    """
    permission_classes = (permissions.AllowAny,)
    
    def post(self, request):
        # Get step 1 data from session
        step1_data = request.session.get('registration_step1')
        if not step1_data:
            return Response({
                'success': False,
                'message': 'Please complete step 1 first.'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        serializer = RegisterStep2Serializer(data=request.data)
        if serializer.is_valid():
            # Create user and profile
            try:
                from datetime import date as date_obj
                # Convert date string to date object if needed
                if isinstance(step1_data.get('birth_date'), str):
                    step1_data['birth_date'] = date_obj.fromisoformat(step1_data['birth_date'])
                
                user = create_user_and_profile(step1_data, serializer.validated_data, phone_obj=None)
                
                # Generate tokens
                refresh = RefreshToken.for_user(user)
                
                # Clear session
                request.session.pop('registration_step1', None)
                
                return Response({
                    'success': True,
                    'message': 'Account created successfully.',
                    'data': {
                        'user': UserSerializer(user).data,
                        'profile': ProfileSerializer(
                            user.profile,
                            context={'request': request}
                        ).data,
                        'tokens': {
                            'refresh': str(refresh),
                            'access': str(refresh.access_token),
                        }
                    }
                }, status=status.HTTP_201_CREATED)
            except Exception as e:
                return Response({
                    'success': False,
                    'message': f'Error creating account: {str(e)}'
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        return Response({
            'success': False,
            'errors': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)


class LoginAPIView(APIView):
    """
    Login endpoint (alternative to JWT token endpoint).
    Returns user data along with tokens.
    """
    permission_classes = (permissions.AllowAny,)
    
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.validated_data['user']
            refresh = RefreshToken.for_user(user)
            
            return Response({
                'success': True,
                'message': 'Login successful.',
                'data': {
                    'user': UserSerializer(user).data,
                    'profile': ProfileSerializer(
                        user.profile,
                        context={'request': request}
                    ).data,
                    'tokens': {
                        'refresh': str(refresh),
                        'access': str(refresh.access_token),
                    }
                }
            }, status=status.HTTP_200_OK)
        
        return Response({
            'success': False,
            'errors': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)


class CheckUsernameAPIView(APIView):
    """
    Check username availability in real-time.
    """
    permission_classes = (permissions.AllowAny,)
    
    def get(self, request):
        username = request.query_params.get('username', '').strip()
        
        if not username:
            return Response({
                'available': False,
                'message': 'Please enter a username',
                'valid': False
            })
        
        # Check length
        if len(username) < 3:
            return Response({
                'available': False,
                'message': 'Username must be at least 3 characters',
                'valid': False
            })
        
        if len(username) > 30:
            return Response({
                'available': False,
                'message': 'Username must be 30 characters or less',
                'valid': False
            })
        
        # Check for spaces
        if " " in username:
            return Response({
                'available': False,
                'message': 'Username cannot contain spaces',
                'valid': False
            })
        
        # Check format
        if not re.match(r"^[a-zA-Z0-9._-]+$", username):
            return Response({
                'available': False,
                'message': 'Use only letters, numbers, dot, dash, underscore',
                'valid': False
            })
        
        # Check reserved
        reserved = get_reserved_usernames()
        if username.lower() in reserved:
            return Response({
                'available': False,
                'message': 'This username is reserved',
                'valid': True
            })
        
        # Check existence
        if User.objects.filter(username__iexact=username).exists():
            return Response({
                'available': False,
                'message': 'This username is already taken',
                'valid': True
            })
        
        return Response({
            'available': True,
            'message': 'Username is available',
            'valid': True
        })


# ==================== PROFILE ====================

class UserProfileAPIView(generics.RetrieveUpdateAPIView):
    """
    Get or update current user's profile.
    """
    serializer_class = ProfileSerializer
    permission_classes = (permissions.IsAuthenticated,)
    
    def get_object(self):
        return self.request.user.profile
    
    def get_serializer_class(self):
        if self.request.method == 'PUT' or self.request.method == 'PATCH':
            return ProfileUpdateSerializer
        return ProfileSerializer
    
    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context
    
    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        
        return Response({
            'success': True,
            'message': 'Profile updated successfully.',
            'data': ProfileSerializer(
                instance,
                context={'request': request}
            ).data
        })


class PublicProfileAPIView(generics.RetrieveAPIView):
    """
    Get public profile by username.
    """
    queryset = User.objects.all()
    serializer_class = PublicProfileSerializer
    permission_classes = (permissions.IsAuthenticated,)
    lookup_field = 'username'
    
    def get_object(self):
        user = get_object_or_404(User, username=self.kwargs['username'])
        return user.profile
    
    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context


class UserSearchAPIView(generics.ListAPIView):
    """
    Search users by username, first name, or last name.
    """
    serializer_class = PublicProfileSerializer
    permission_classes = (permissions.IsAuthenticated,)
    pagination_class = StandardResultsSetPagination
    
    def get_queryset(self):
        query = self.request.query_params.get('q', '').strip()
        if not query:
            return Profile.objects.none()
        
        # Search in username, first_name, last_name
        users = User.objects.filter(
            Q(username__icontains=query) |
            Q(first_name__icontains=query) |
            Q(last_name__icontains=query)
        ).exclude(id=self.request.user.id)
        
        return Profile.objects.filter(user__in=users)
    
    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context


class ProfilePictureUploadAPIView(APIView):
    """Upload profile picture directly to Cloudinary."""
    permission_classes = (permissions.IsAuthenticated,)
    
    def post(self, request):
        if 'profile_picture' not in request.FILES:
            return Response({
                'success': False,
                'message': 'No file provided'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            from media_storage.models import CloudinaryMedia, UserMediaProfile
            import cloudinary
            import cloudinary.uploader
            
            image = request.FILES['profile_picture']
            
            # Upload to Cloudinary
            upload_result = cloudinary.uploader.upload(
                image,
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
            
            return Response({
                'success': True,
                'message': 'Profile picture updated successfully.',
                'data': {
                    'profile_picture_url': media_profile.profile_picture_url,
                    'media_id': cloudinary_media.id
                }
            })
            
        except Exception as e:
            return Response({
                'success': False,
                'message': f'Upload failed: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class CoverPhotoUploadAPIView(APIView):
    """Upload cover photo directly to Cloudinary."""
    permission_classes = (permissions.IsAuthenticated,)
    
    def post(self, request):
        if 'cover_photo' not in request.FILES:
            return Response({
                'success': False,
                'message': 'No file provided'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            from media_storage.models import CloudinaryMedia, UserMediaProfile
            import cloudinary
            import cloudinary.uploader
            
            image = request.FILES['cover_photo']
            
            # Upload to Cloudinary
            upload_result = cloudinary.uploader.upload(
                image,
                folder=f'cover_photos/{request.user.id}',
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
                purpose='cover_photo'
            )
            
            # Update UserMediaProfile
            media_profile, created = UserMediaProfile.objects.get_or_create(user=request.user)
            
            # Delete old cover photo if exists
            if media_profile.cover_photo:
                old_media = media_profile.cover_photo
                media_profile.cover_photo = cloudinary_media
                media_profile.save()
                old_media.delete()  # Also deletes from Cloudinary
            else:
                media_profile.cover_photo = cloudinary_media
                media_profile.save()
            
            return Response({
                'success': True,
                'message': 'Cover photo updated successfully.',
                'data': {
                    'cover_photo_url': media_profile.cover_photo_url,
                    'media_id': cloudinary_media.id
                }
            })
            
        except Exception as e:
            return Response({
                'success': False,
                'message': f'Upload failed: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# ==================== PASSWORD ====================

class PasswordChangeAPIView(APIView):
    """
    Change user password.
    """
    permission_classes = (permissions.IsAuthenticated,)
    
    def post(self, request):
        serializer = PasswordChangeSerializer(
            data=request.data,
            context={'request': request}
        )
        if serializer.is_valid():
            user = request.user
            user.set_password(serializer.validated_data['new_password'])
            user.save()
            return Response({
                'success': True,
                'message': 'Password changed successfully.'
            }, status=status.HTTP_200_OK)
        
        return Response({
            'success': False,
            'errors': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)


# ==================== CONNECTIONS ====================

class ConnectionRequestAPIView(APIView):
    """
    Send a connection/friend request.
    """
    permission_classes = (permissions.IsAuthenticated,)
    
    def post(self, request, username):
        receiver = get_object_or_404(User, username=username)
        
        if receiver == request.user:
            return Response({
                'success': False,
                'message': 'You cannot send a request to yourself.'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        from connection.models import Link
        
        # Check if link already exists
        existing_link = Link.objects.filter(
            (Q(sender=request.user, receiver=receiver) |
             Q(sender=receiver, receiver=request.user))
        ).first()
        
        if existing_link:
            if existing_link.status == 'accepted':
                return Response({
                    'success': False,
                    'message': 'You are already connected.'
                }, status=status.HTTP_400_BAD_REQUEST)
            elif existing_link.status == 'pending':
                if existing_link.sender == request.user:
                    return Response({
                        'success': False,
                        'message': 'Request already sent.'
                    }, status=status.HTTP_400_BAD_REQUEST)
                else:
                    # Accept the existing request
                    existing_link.status = 'accepted'
                    existing_link.save()
                    return Response({
                        'success': True,
                        'message': 'Connection request accepted.',
                        'data': {
                            'status': 'accepted',
                            'sender': UserSerializer(existing_link.sender).data,
                            'receiver': UserSerializer(existing_link.receiver).data
                        }
                    })
        
        # Create new request
        link = Link.objects.create(
            sender=request.user,
            receiver=receiver,
            status='pending'
        )
        
        return Response({
            'success': True,
            'message': 'Connection request sent.',
            'data': {
                'status': 'pending',
                'sender': UserSerializer(link.sender).data,
                'receiver': UserSerializer(link.receiver).data
            }
        }, status=status.HTTP_201_CREATED)


class ConnectionResponseAPIView(APIView):
    """
    Accept or reject a connection request.
    """
    permission_classes = (permissions.IsAuthenticated,)
    
    def post(self, request, username, action):
        if action not in ['accept', 'reject']:
            return Response({
                'success': False,
                'message': 'Invalid action. Use "accept" or "reject".'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        sender = get_object_or_404(User, username=username)
        from connection.models import Link
        
        link = Link.objects.filter(
            sender=sender,
            receiver=request.user,
            status='pending'
        ).first()
        
        if not link:
            return Response({
                'success': False,
                'message': 'No pending request found.'
            }, status=status.HTTP_404_NOT_FOUND)
        
        if action == 'accept':
            link.status = 'accepted'
            link.save()
            return Response({
                'success': True,
                'message': 'Connection request accepted.',
                'data': {
                    'status': 'accepted',
                    'sender': UserSerializer(link.sender).data,
                    'receiver': UserSerializer(link.receiver).data
                }
            })
        else:
            link.status = 'rejected'
            link.save()
            return Response({
                'success': True,
                'message': 'Connection request rejected.'
            })


class ConnectionsListAPIView(generics.ListAPIView):
    """
    Get list of user's connections (accepted links).
    """
    serializer_class = PublicProfileSerializer
    permission_classes = (permissions.IsAuthenticated,)
    pagination_class = StandardResultsSetPagination
    
    def get_queryset(self):
        from connection.models import Link
        user = self.request.user
        
        links = Link.objects.filter(
            (Q(sender=user) | Q(receiver=user)),
            status='accepted'
        )
        
        connected_user_ids = []
        for link in links:
            if link.sender == user:
                connected_user_ids.append(link.receiver.id)
            else:
                connected_user_ids.append(link.sender.id)
        
        return Profile.objects.filter(user_id__in=connected_user_ids)
    
    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context


class PendingRequestsAPIView(generics.ListAPIView):
    """
    Get list of pending connection requests (received).
    """
    serializer_class = UserSerializer
    permission_classes = (permissions.IsAuthenticated,)
    pagination_class = StandardResultsSetPagination
    
    def get_queryset(self):
        from connection.models import Link
        return User.objects.filter(
            received_links__receiver=self.request.user,
            received_links__status='pending'
        ).distinct()


# ==================== CONTACT DISCOVERY ====================

class ContactDiscoveryAPIView(APIView):
    """
    Find users from phone contacts (LinkedIn-style discovery).
    Accepts list of phone numbers and returns matching users.
    """
    permission_classes = (permissions.IsAuthenticated,)
    
    def post(self, request):
        phone_numbers = request.data.get('phone_numbers', [])
        
        if not phone_numbers or not isinstance(phone_numbers, list):
            return Response({
                'success': False,
                'message': 'Please provide a list of phone numbers.'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if len(phone_numbers) > 1000:  # Limit to prevent abuse
            return Response({
                'success': False,
                'message': 'Maximum 1000 phone numbers allowed per request.'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        matching_profiles = []
        
        for phone_str in phone_numbers:
            try:
                # Normalize phone number - remove all non-digit except +
                cleaned_phone = re.sub(r'[^\d+]', '', str(phone_str))
                
                # Try exact match first
                profile = Profile.objects.filter(
                    phone=cleaned_phone,
                    phone_verified=True,  # Only show verified numbers
                    allow_contact_discovery=True  # User must allow discovery
                ).exclude(user=request.user).select_related('user').first()
                
                if profile:
                    matching_profiles.append(profile)
                else:
                    # Try matching by country_code + phone_number
                    # Extract country code (assuming format +XX...)
                    if cleaned_phone.startswith('+'):
                        # Try to match with different country code formats
                        for code_len in range(1, 5):  # Country codes are 1-4 digits
                            if len(cleaned_phone) > code_len + 1:
                                potential_code = cleaned_phone[:code_len + 1]  # +1 to include +
                                potential_number = cleaned_phone[code_len + 1:]
                                
                                profile = Profile.objects.filter(
                                    country_code=potential_code,
                                    phone_number=potential_number,
                                    phone_verified=True,
                                    allow_contact_discovery=True
                                ).exclude(user=request.user).select_related('user').first()
                                
                                if profile:
                                    matching_profiles.append(profile)
                                    break
            except Exception as e:
                continue  # Skip invalid numbers
        
        # Remove duplicates
        seen_ids = set()
        unique_profiles = []
        for profile in matching_profiles:
            if profile.id not in seen_ids:
                seen_ids.add(profile.id)
                unique_profiles.append(profile)
        
        serializer = PublicProfileSerializer(unique_profiles, many=True, context={'request': request})
        
        return Response({
            'success': True,
            'count': len(unique_profiles),
            'results': serializer.data
        })


class VerifyPhoneAPIView(APIView):
    """Verify phone number with OTP (SMS)."""
    permission_classes = (permissions.IsAuthenticated,)
    
    def post(self, request):
        verification_code = request.data.get('code')
        
        if not verification_code:
            return Response({
                'success': False,
                'message': 'Verification code is required.'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Check if code matches (store in session or cache)
        stored_code = request.session.get('phone_verification_code')
        stored_phone = request.session.get('phone_verification_phone')
        
        if verification_code == stored_code and stored_phone:
            profile = request.user.profile
            
            # Verify the phone matches
            if profile.phone == stored_phone:
                profile.phone_verified = True
                profile.phone_verified_at = timezone.now()
                profile.save()
                
                request.session.pop('phone_verification_code', None)
                request.session.pop('phone_verification_phone', None)
                
                return Response({
                    'success': True,
                    'message': 'Phone number verified successfully.'
                })
        
        return Response({
            'success': False,
            'message': 'Invalid verification code.'
        }, status=status.HTTP_400_BAD_REQUEST)


class SendPhoneVerificationAPIView(APIView):
    """Send OTP to phone number for verification."""
    permission_classes = (permissions.IsAuthenticated,)
    
    def post(self, request):
        phone = request.data.get('phone')
        
        if not phone:
            return Response({
                'success': False,
                'message': 'Phone number is required.'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        profile = request.user.profile
        
        # Verify phone belongs to user
        if profile.phone != phone:
            return Response({
                'success': False,
                'message': 'Phone number does not match your account.'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Generate 6-digit OTP
        import random
        otp_code = str(random.randint(100000, 999999))
        
        # Store in session
        request.session['phone_verification_code'] = otp_code
        request.session['phone_verification_phone'] = phone
        
        # TODO: In production, send SMS via Twilio, AWS SNS, etc.
        # TODO: Integrate SMS provider (Twilio, Africa's Talking, etc.)
        # In production: send_sms(phone, f"Your Mososi verification code is: {otp_code}")
        # For development testing, check console/logs
        
        import logging
        logger = logging.getLogger(__name__)
        if settings.DEBUG:
            logger.info(f"[DEV ONLY] OTP for {phone}: {otp_code}")
        
        return Response({
            'success': True,
            'message': 'Verification code sent to your phone.',
        })
