# Multi-Method Login Implementation

## Overview
Users can now log in using **username**, **email**, or **phone number** on both web and mobile platforms.

## Backend Changes

### 1. Login Serializer (`accounts/serializers.py`)
```python
class LoginSerializer(serializers.Serializer):
    """Login serializer - accepts username, email, or phone number."""
    username_or_email_or_phone = serializers.CharField(required=True)
    password = serializers.CharField(write_only=True, required=True)
```

**Authentication Flow:**
1. Try authentication with username
2. If fails, lookup user by email → authenticate
3. If fails, lookup user by phone (normalized) → authenticate
4. If all fail, return error

**Phone Normalization:** Removes all characters except digits and `+` sign

### 2. Login View (`accounts/views.py`)
Updated `login_view` to support phone number authentication:
- Added phone number lookup via Profile model
- Normalized phone numbers for consistent matching
- Updated error message to mention all three methods

### 3. API View (`accounts/api_views.py`)
`LoginAPIView` now accepts `username_or_email_or_phone` parameter and returns appropriate error messages.

## Frontend Changes

### Web (Django Templates)

**File:** `accounts/templates/accounts/login.html`

**Changes:**
- Label: "Username, Email, or Phone"
- Placeholder: "Enter username, email, or phone number"
- Subtitle: "Sign in with username, email, or phone number"

### Mobile (Flutter)

**Files Updated:**
1. `auth_repository.dart` - API parameter changed to `username_or_email_or_phone`
2. `login_screen.dart` - UI updated with new labels and hints

**Changes:**
- Label: "Username, Email, or Phone"
- Hint: "Enter your username, email, or phone number"
- Subtitle: "Sign in with username, email, or phone"
- Input validation message updated

## Usage Examples

### API Request
```json
POST /api/v1/login/
Content-Type: application/json

{
  "username_or_email_or_phone": "+1234567890",
  "password": "SecurePass123"
}
```

### Supported Formats

#### Username
```
johndoe
```

#### Email
```
johndoe@example.com
john.doe@example.com
```

#### Phone Number
All formats are normalized:
```
+1234567890
+1 (234) 567-890
1234567890
+1-234-567-890
```

## Implementation Details

### Phone Number Normalization
```python
import re
normalized_phone = re.sub(r'[^\d+]', '', phone_input)
```

This removes:
- Spaces
- Dashes
- Parentheses
- Any other non-digit characters (except `+`)

### Database Lookup
- Username: Direct authentication with `authenticate()`
- Email: Lookup User, then authenticate with username
- Phone: Lookup Profile, get User, then authenticate with username

### Security Considerations
1. **Same Authentication System:** All three methods use Django's built-in authentication
2. **No Password Leakage:** Password is only passed to `authenticate()`, never stored or logged
3. **Unique Phone Numbers:** Enforced at database level via unique constraint
4. **Rate Limiting:** Should be added in production (e.g., django-ratelimit)

## Error Handling

### Invalid Credentials
**Message:** "Invalid credentials. Please check your username/email/phone and password."

This generic message:
- Doesn't reveal which field is wrong (security best practice)
- Covers all three authentication methods
- Prevents user enumeration attacks

### Empty Fields
Web form validates fields before submission. Mobile app shows inline validation errors.

## Testing

### Test Cases
1. **Username Login**
   - Valid username + correct password ✓
   - Valid username + wrong password ✗
   - Invalid username ✗

2. **Email Login**
   - Valid email + correct password ✓
   - Valid email + wrong password ✗
   - Invalid email ✗

3. **Phone Login**
   - Valid phone (any format) + correct password ✓
   - Valid phone + wrong password ✗
   - Unregistered phone ✗
   - Phone with various formats (spaces, dashes, etc.) ✓

### Manual Testing
```bash
# Create test user with phone
python manage.py shell

from django.contrib.auth.models import User
from accounts.models import Profile

user = User.objects.create_user(
    username='testuser',
    email='test@example.com',
    password='TestPass123'
)

profile = user.profile
profile.phone = '+1234567890'
profile.save()

# Now test login with:
# - username: testuser
# - email: test@example.com
# - phone: +1234567890 (or 1234567890, or +1-234-567-890, etc.)
```

## Migration Notes

### No Database Changes Required
This feature uses existing fields:
- User.username
- User.email
- Profile.phone (already added in previous migration)

### Backward Compatibility
- Existing login forms continue to work
- Old API clients using `username_or_email` will need to update to `username_or_email_or_phone`

## Future Enhancements

1. **SMS-based Login:** Send OTP to phone for passwordless login
2. **Social Login:** Add Google, Facebook, etc.
3. **Biometric Login:** For mobile apps
4. **Remember Device:** Trusted device management
5. **Login History:** Track login attempts and devices

## Documentation

See `TEST_LOGIN_CREDENTIALS.md` for detailed testing guide and API examples.

## Summary

✅ **Backend:** Login serializer and views support all three methods
✅ **Web:** Updated login form and messages
✅ **Mobile:** Updated login screen UI and API calls
✅ **Security:** Phone normalization and consistent error messages
✅ **Testing:** Manual testing guide provided
✅ **Documentation:** Implementation guide and API examples

Users can now seamlessly log in using their preferred identifier!
