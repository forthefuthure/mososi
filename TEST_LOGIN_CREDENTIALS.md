# Login Testing Guide

## Multi-Method Authentication

Users can now log in using any of the following methods:

### 1. Username
```
Username: johndoe
Password: [user's password]
```

### 2. Email
```
Email: johndoe@example.com
Password: [user's password]
```

### 3. Phone Number
```
Phone: +1234567890
Password: [user's password]
```

## Implementation Details

### Backend
- **Serializer**: `LoginSerializer` accepts `username_or_email_or_phone`
- **Authentication Flow**:
  1. Try username authentication
  2. If fails, try email lookup → authenticate with username
  3. If fails, try phone lookup → authenticate with username
- **Phone Normalization**: Removes all non-digit characters except `+`

### Web (Django Templates)
- **Form Field**: `username_or_email` (accepts all three types)
- **Placeholder**: "Enter username, email, or phone number"
- **Label**: "Username, Email, or Phone"

### Mobile (Flutter)
- **API Parameter**: `username_or_email_or_phone`
- **UI Label**: "Username, Email, or Phone"
- **Hint**: "Enter your username, email, or phone number"

## Testing Scenarios

### Successful Login
1. **Username**: Enter valid username + password
2. **Email**: Enter valid email + password
3. **Phone**: Enter valid phone (with or without formatting) + password
   - Examples: `+1234567890`, `+1 (234) 567-890`, `1234567890`

### Failed Login
- Invalid username/email/phone
- Correct identifier but wrong password
- Non-existent phone number

## Error Messages

### Backend
- "Invalid credentials. Please check your username/email/phone and password."

### Mobile
- Inherits backend error message

### Web
- "Invalid credentials. Please check your username/email/phone and password."

## Notes

1. **Phone Number Format**: The system normalizes phone numbers by removing spaces, dashes, and parentheses
2. **Case Sensitivity**: Usernames and emails are case-insensitive for lookup
3. **Security**: All three methods use the same Django authentication system
4. **Database**: Phone numbers must be stored in the Profile model with the `phone` field

## API Examples

### Login with Username
```json
POST /api/v1/login/
{
  "username_or_email_or_phone": "johndoe",
  "password": "SecurePass123"
}
```

### Login with Email
```json
POST /api/v1/login/
{
  "username_or_email_or_phone": "johndoe@example.com",
  "password": "SecurePass123"
}
```

### Login with Phone
```json
POST /api/v1/login/
{
  "username_or_email_or_phone": "+1234567890",
  "password": "SecurePass123"
}
```

### Successful Response
```json
{
  "success": true,
  "message": "Login successful.",
  "data": {
    "user": {
      "id": 1,
      "username": "johndoe",
      "first_name": "John",
      "last_name": "Doe",
      "email": "johndoe@example.com",
      "profile_picture_url": "..."
    },
    "profile": {
      "user": {...},
      "phone": "+1234567890",
      "phone_verified": true,
      "..."
    },
    "tokens": {
      "refresh": "...",
      "access": "..."
    }
  }
}
```

### Error Response
```json
{
  "success": false,
  "message": "Invalid credentials.",
  "errors": {
    "non_field_errors": [
      "Invalid credentials. Please check your username/email/phone and password."
    ]
  }
}
```
