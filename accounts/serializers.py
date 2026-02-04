from rest_framework import serializers
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth import authenticate
from .models import Profile
from datetime import date


class UserSerializer(serializers.ModelSerializer):
    """Basic user serializer for nested use."""
    profile_picture_url = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = ('id', 'username', 'first_name', 'last_name', 'email', 'date_joined', 'profile_picture_url')
        read_only_fields = ('id', 'date_joined')
    
    def get_profile_picture_url(self, obj):
        if hasattr(obj, 'profile') and obj.profile.profile_picture:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.profile.profile_picture.url)
            return obj.profile.profile_picture.url
        return None


class ProfileSerializer(serializers.ModelSerializer):
    """Profile serializer with nested user data."""
    user = UserSerializer(read_only=True)
    profile_picture_url = serializers.SerializerMethodField()
    cover_photo_url = serializers.SerializerMethodField()
    phone_verified = serializers.ReadOnlyField()
    
    class Meta:
        model = Profile
        fields = (
            'user', 'gender', 'bios', 'location', 'country', 'occupation', 
            'birth_date', 'website', 'website_name', 'phone', 'phone_verified',
            'profile_picture', 'profile_picture_url', 'cover_photo', 'cover_photo_url',
            'facebook', 'instagram', 'twitter', 'linkedin', 'joined_at',
            'allow_contact_discovery'
        )
        read_only_fields = ('joined_at', 'phone_verified')
    
    def get_profile_picture_url(self, obj):
        if obj.profile_picture:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.profile_picture.url)
            return obj.profile_picture.url
        return None
    
    def get_cover_photo_url(self, obj):
        if obj.cover_photo:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.cover_photo.url)
            return obj.cover_photo.url
        return None


class PublicProfileSerializer(serializers.ModelSerializer):
    """Public profile serializer (limited fields)."""
    user = UserSerializer(read_only=True)
    profile_picture_url = serializers.SerializerMethodField()
    cover_photo_url = serializers.SerializerMethodField()
    
    class Meta:
        model = Profile
        fields = (
            'user', 'bios', 'location', 'country', 'occupation',
            'profile_picture_url', 'cover_photo_url', 'joined_at'
        )
        read_only_fields = ('joined_at',)
    
    def get_profile_picture_url(self, obj):
        if obj.profile_picture:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.profile_picture.url)
            return obj.profile_picture.url
        return None
    
    def get_cover_photo_url(self, obj):
        if obj.cover_photo:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.cover_photo.url)
            return obj.cover_photo.url
        return None


class RegisterStep1Serializer(serializers.Serializer):
    """Step 1: Basic identity information."""
    first_name = serializers.CharField(max_length=50, required=True)
    last_name = serializers.CharField(max_length=50, required=True)
    birth_date = serializers.DateField(required=True)
    country = serializers.CharField(max_length=100, required=True)
    country_code = serializers.CharField(max_length=5, required=True)  # e.g., "+1", "+91"
    phone_number = serializers.CharField(max_length=15, required=True)  # Without country code
    
    def validate_phone_number(self, value):
        import re
        # Remove any non-digit characters
        cleaned = re.sub(r'\D', '', value)
        if not cleaned or len(cleaned) < 7 or len(cleaned) > 15:
            raise serializers.ValidationError('Phone number must be 7-15 digits')
        return cleaned
    
    def validate_country_code(self, value):
        if not value.startswith('+'):
            raise serializers.ValidationError('Country code must start with +')
        if not value[1:].isdigit():
            raise serializers.ValidationError('Country code must contain only digits after +')
        return value
    
    def validate_birth_date(self, value):
        from django.conf import settings
        min_age = getattr(settings, 'MINIMUM_REGISTRATION_AGE', 13)
        today = date.today()
        age = today.year - value.year - ((today.month, today.day) < (value.month, value.day))
        
        if age < min_age:
            raise serializers.ValidationError(
                f"You must be at least {min_age} years old to register."
            )
        if value > today:
            raise serializers.ValidationError("Birth date cannot be in the future.")
        return value
    
    def validate(self, attrs):
        country_code = attrs.get('country_code', '').strip()
        phone_number = attrs.get('phone_number', '').strip()
        
        # Combine to create full phone number
        full_phone = f"{country_code}{phone_number}"
        
        # Check uniqueness
        from .models import Profile
        if Profile.objects.filter(phone=full_phone).exists():
            raise serializers.ValidationError({
                'phone_number': 'This phone number is already registered.'
            })
        
        # Also check unique constraint
        if Profile.objects.filter(
            country_code=country_code,
            phone_number=phone_number
        ).exists():
            raise serializers.ValidationError({
                'phone_number': 'This phone number is already registered.'
            })
        
        attrs['full_phone'] = full_phone
        return attrs


class RegisterStep2Serializer(serializers.Serializer):
    """Step 2: Account credentials."""
    username = serializers.CharField(max_length=30, required=True)
    email = serializers.EmailField(required=True)
    password = serializers.CharField(write_only=True, required=True, min_length=3)
    password_confirm = serializers.CharField(write_only=True, required=True)
    
    def validate_username(self, value):
        import re
        from .forms import get_reserved_usernames
        
        if " " in value:
            raise serializers.ValidationError("Username cannot contain spaces.")
        
        if not re.match(r"^[a-zA-Z0-9._-]{3,30}$", value):
            raise serializers.ValidationError(
                "Use 3–30 characters: letters, numbers, dot, dash, underscore only."
            )
        
        reserved = get_reserved_usernames()
        if value.lower() in reserved:
            raise serializers.ValidationError("This username is reserved.")
        
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError("This username is already taken.")
        
        return value
    
    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("This email is already in use.")
        return value.lower()
    
    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError({
                'password_confirm': 'Passwords do not match.'
            })
        return attrs


class LoginSerializer(serializers.Serializer):
    """Login serializer - accepts username, email, or phone number."""
    username_or_email_or_phone = serializers.CharField(required=True)
    password = serializers.CharField(write_only=True, required=True)
    
    def validate(self, attrs):
        identifier = attrs.get('username_or_email_or_phone')
        password = attrs.get('password')
        
        user = None
        
        # Try username first
        user = authenticate(username=identifier, password=password)
        
        # If username fails, try email
        if user is None:
            try:
                user_obj = User.objects.get(email=identifier)
                user = authenticate(username=user_obj.username, password=password)
            except User.DoesNotExist:
                pass
        
        # If email fails, try phone number
        if user is None:
            try:
                # Normalize phone number for lookup
                import re
                normalized_phone = re.sub(r'[^\d+]', '', identifier)
                
                # Try to find profile with this phone
                from .models import Profile
                profile = Profile.objects.filter(phone=normalized_phone).select_related('user').first()
                
                if profile:
                    user = authenticate(username=profile.user.username, password=password)
            except Exception:
                pass
        
        if not user:
            raise serializers.ValidationError(
                'Invalid credentials. Please check your username/email/phone and password.'
            )
        
        attrs['user'] = user
        return attrs


class PasswordChangeSerializer(serializers.Serializer):
    """Password change serializer."""
    old_password = serializers.CharField(write_only=True, required=True)
    new_password = serializers.CharField(write_only=True, required=True, min_length=3)
    new_password_confirm = serializers.CharField(write_only=True, required=True)
    
    def validate_old_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError('Current password is incorrect.')
        return value
    
    def validate(self, attrs):
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError({
                'new_password_confirm': 'New passwords do not match.'
            })
        validate_password(attrs['new_password'])
        return attrs


class ProfileUpdateSerializer(serializers.ModelSerializer):
    """Profile update serializer."""
    first_name = serializers.CharField(source='user.first_name', required=False)
    last_name = serializers.CharField(source='user.last_name', required=False)
    email = serializers.EmailField(source='user.email', required=False)
    allow_contact_discovery = serializers.BooleanField(required=False)
    
    class Meta:
        model = Profile
        fields = (
            'first_name', 'last_name', 'email', 'gender', 'bios', 
            'location', 'country', 'occupation', 'birth_date', 
            'website', 'website_name', 'phone', 'profile_picture', 
            'cover_photo', 'facebook', 'instagram', 'twitter', 'linkedin',
            'allow_contact_discovery'
        )
    
    def update(self, instance, validated_data):
        user_data = validated_data.pop('user', {})
        
        # Update user fields
        if user_data:
            user = instance.user
            for key, value in user_data.items():
                setattr(user, key, value)
            user.save()
        
        # Update profile fields
        for key, value in validated_data.items():
            setattr(instance, key, value)
        instance.save()
        
        return instance
