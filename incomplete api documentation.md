# Mososi Mobile API Documentation

**Base URL:** `http://your-domain.com/api/v1/`

**Authentication:** All endpoints (except login/register) require JWT token in header:
```
Authorization: Bearer <access_token>
```

---

## 📱 Authentication Endpoints

### 1. Login
**POST** `/api/v1/login/`

**Request Body:**
```json
{
  "username_or_email": "user@example.com",
  "password": "password123"
}
```

**Response:**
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
      "email": "john@example.com",
      "date_joined": "2024-01-01T00:00:00Z"
    },
    "profile": {
      "user": {...},
      "gender": "M",
      "bios": "Bio text",
      "profile_picture_url": "http://...",
      ...
    },
    "tokens": {
      "refresh": "eyJ0eXAiOiJKV1QiLCJhbGc...",
      "access": "eyJ0eXAiOiJKV1QiLCJhbGc..."
    }
  }
}
```

### 2. Register Step 1
**POST** `/api/v1/register/step-1/`

**Request Body:**
```json
{
  "first_name": "John",
  "last_name": "Doe",
  "birth_date": "2000-01-15",
  "country": "United States"
}
```

**Response:**
```json
{
  "success": true,
  "message": "Step 1 completed. Proceed to step 2.",
  "data": {
    "first_name": "John",
    "last_name": "Doe",
    "birth_date": "2000-01-15",
    "country": "United States"
  }
}
```

### 3. Register Step 2
**POST** `/api/v1/register/step-2/`

**Request Body:**
```json
{
  "username": "johndoe",
  "email": "john@example.com",
  "password": "SecurePass123",
  "password_confirm": "SecurePass123"
}
```

**Response:** Same as login response with user, profile, and tokens.

### 4. Check Username Availability
**GET** `/api/v1/check-username/?username=johndoe`

**Response:**
```json
{
  "available": true,
  "message": "Username is available",
  "valid": true
}
```

### 5. Refresh Token
**POST** `/api/v1/token/refresh/`

**Request Body:**
```json
{
  "refresh": "eyJ0eXAiOiJKV1QiLCJhbGc..."
}
```

**Response:**
```json
{
  "access": "eyJ0eXAiOiJKV1QiLCJhbGc..."
}
```

---

## 👤 Profile Endpoints

### 1. Get Current Profile
**GET** `/api/v1/profile/`

**Headers:** `Authorization: Bearer <token>`

**Response:**
```json
{
  "user": {...},
  "gender": "M",
  "bios": "Bio text",
  "location": "New York",
  "country": "United States",
  "profile_picture_url": "http://...",
  "cover_photo_url": "http://...",
  ...
}
```

### 2. Update Profile
**PUT/PATCH** `/api/v1/profile/`

**Request Body:**
```json
{
  "first_name": "John",
  "last_name": "Doe",
  "email": "newemail@example.com",
  "bios": "Updated bio",
  "location": "Los Angeles",
  "occupation": "Developer"
}
```

### 3. Get Public Profile
**GET** `/api/v1/profile/<username>/`

### 4. Search Users
**GET** `/api/v1/users/search/?q=john&page=1&page_size=20`

**Query Parameters:**
- `q`: Search query (required)
- `page`: Page number (default: 1)
- `page_size`: Items per page (default: 20, max: 100)

---

## 🔐 Password Management

### Change Password
**POST** `/api/v1/password/change/`

**Request Body:**
```json
{
  "old_password": "oldpass123",
  "new_password": "newpass123",
  "new_password_confirm": "newpass123"
}
```

**Response:**
```json
{
  "success": true,
  "message": "Password changed successfully."
}
```

---

## 👥 Connection/Friend Endpoints

### 1. Send Connection Request
**POST** `/api/v1/connections/<username>/request/`

**Response:**
```json
{
  "success": true,
  "message": "Connection request sent.",
  "data": {
    "status": "pending",
    "sender": {...},
    "receiver": {...}
  }
}
```

### 2. Accept/Reject Connection Request
**POST** `/api/v1/connections/<username>/accept/`
**POST** `/api/v1/connections/<username>/reject/`

### 3. Get Connections List
**GET** `/api/v1/connections/?page=1&page_size=20`

### 4. Get Pending Requests
**GET** `/api/v1/connections/requests/?page=1&page_size=20`

---

## 📝 Social Feed Endpoints

### 1. Get Posts
**GET** `/api/v1/social/?page=1&page_size=20`

### 2. Create Post
**POST** `/api/v1/social/`

**Request Body:**
```json
{
  "content": "Post content here",
  "image": "<file>"
}
```

### 3. Get Post Detail
**GET** `/api/v1/social/<id>/`

### 4. Like/Unlike Post
**POST** `/api/v1/social/<id>/like/`

### 5. Comment on Post
**POST** `/api/v1/social/<post_id>/comment/`

**Request Body:**
```json
{
  "content": "Comment text"
}
```

### 6. Like Comment
**POST** `/api/v1/social/comment/<comment_id>/like/`

---

## 💼 Business Feed Endpoints

### 1. Get Business Posts
**GET** `/api/v1/business/?page=1&page_size=20`

### 2. Save Business Post
**POST** `/api/v1/business/<id>/save/`

### 3. Request Collaboration
**POST** `/api/v1/business/<id>/collab/`

---

## 📚 Learn Feed Endpoints

### 1. Get Questions
**GET** `/api/v1/learn/?page=1&page_size=20`

### 2. Answer Question
**POST** `/api/v1/learn/<question_id>/answer/`

### 3. Upvote Question
**POST** `/api/v1/learn/<id>/upvote/`

### 4. Mark as Solved
**POST** `/api/v1/learn/<id>/solve/`

---

## 🎬 Entertainment Feed Endpoints

### 1. Get Media Feed
**GET** `/api/v1/entertainment/?page=1&page_size=20`

### 2. Like Media
**POST** `/api/v1/entertainment/<id>/like/`

### 3. Increment View
**POST** `/api/v1/entertainment/<id>/view/`

### 4. Comment on Media
**POST** `/api/v1/entertainment/<id>/comment/`

---

## 📺 Live Feed Endpoints

### 1. Get Active Live Sessions
**GET** `/api/v1/live/`

**Response:**
```json
{
  "count": 10,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 1,
      "channel": {
        "id": 1,
        "name": "My Channel",
        "unique_number": 1001,
        "description": "Channel description",
        "owner": {...},
        "follower_count": 50,
        "is_followed": false,
        "is_owner": true,
        "active_session": {...},
        "camera_operators": [...],
        "created_at": "2024-01-01T00:00:00Z"
      },
      "host": {...},
      "title": "Live Stream Title",
      "is_active": true,
      "camera_count": 2,
      "active_camera": "123",
      "director": {...},
      "camera_operators": [...],
      "camera_operator_ids": [1, 2],
      "is_director": true,
      "is_camera_operator": false,
      "is_host": true,
      "is_following": false,
      "livekit_room_name": "session_abc123",
      "created_at": "2024-01-01T00:00:00Z"
    }
  ]
}
```

### 2. Get Live Session Detail
**GET** `/api/v1/live/sessions/<session_id>/`

### 3. Create Live Session
**POST** `/api/v1/live/sessions/create/`

**Request Body:**
```json
{
  "channel_id": 1,
  "title": "My Live Stream"
}
```

**Response:** Same as session detail response.

### 4. End Live Session
**POST** `/api/v1/live/sessions/<session_id>/end/`

**Response:**
```json
{
  "success": true,
  "message": "Live session ended successfully."
}
```

### 5. Get LiveKit Token
**POST** `/api/v1/live/sessions/<session_id>/token/`

**Response:**
```json
{
  "success": true,
  "data": {
    "token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
    "url": "wss://your-livekit-server.com",
    "role": "director"
  }
}
```

**Roles:** `director`, `camera`, `viewer`

### 6. Switch Active Camera (Director Only)
**POST** `/api/v1/live/sessions/<session_id>/switch-camera/`

**Request Body:**
```json
{
  "active_camera": "123"
}
```

**Response:**
```json
{
  "success": true,
  "message": "Active feed updated successfully."
}
```

### 7. List Channels
**GET** `/api/v1/live/channels/?filter=owned|following|other`

**Query Parameters:**
- `filter`: `owned` (user's channels), `following` (followed channels), `other` (all others), or omit for all

**Response:**
```json
{
  "count": 20,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 1,
      "name": "My Channel",
      "unique_number": 1001,
      "description": "Channel description",
      "owner": {...},
      "follower_count": 50,
      "is_followed": false,
      "is_owner": true,
      "active_session": {...},
      "camera_operators": [...],
      "created_at": "2024-01-01T00:00:00Z",
      "updated_at": "2024-01-01T00:00:00Z"
    }
  ]
}
```

### 8. Get Channel Detail
**GET** `/api/v1/live/channels/<channel_id>/`

### 9. Create Channel
**POST** `/api/v1/live/channels/`

**Request Body:**
```json
{
  "name": "My New Channel",
  "description": "Optional description"
}
```

**Response:** Channel detail response.

### 10. Update Channel
**PUT/PATCH** `/api/v1/live/channels/<channel_id>/`

**Request Body:**
```json
{
  "name": "Updated Channel Name",
  "description": "Updated description"
}
```

### 11. Delete Channel
**DELETE** `/api/v1/live/channels/<channel_id>/`

### 12. Follow/Unfollow Channel
**POST** `/api/v1/live/channels/<channel_id>/follow/`

**Response:**
```json
{
  "success": true,
  "message": "Channel followed successfully.",
  "data": {
    "followed": true,
    "follower_count": 51
  }
}
```

### 13. Add Camera Operator to Channel
**POST** `/api/v1/live/channels/<channel_id>/camera-operators/`

**Request Body:**
```json
{
  "username": "operator_username"
}
```

**Response:**
```json
{
  "success": true,
  "message": "operator_username added as camera operator"
}
```

### 14. Remove Camera Operator from Channel
**DELETE** `/api/v1/live/channels/<channel_id>/camera-operators/`

**Request Body:**
```json
{
  "username": "operator_username"
}
```

**Response:**
```json
{
  "success": true,
  "message": "operator_username removed from camera operators"
}
```

### 15. Search Users for Camera Operators
**GET** `/api/v1/live/channels/<channel_id>/camera-operators/search/?q=john`

**Response:**
```json
{
  "success": true,
  "data": {
    "users": [
      {
        "id": 1,
        "username": "johndoe",
        "first_name": "John",
        "last_name": "Doe",
        "email": "john@example.com",
        "profile_picture_url": "http://...",
        "full_name": "John Doe"
      }
    ]
  }
}
```

---

## 💬 Chat Endpoints

### 1. Get Chat Partners
**GET** `/api/v1/chat/partners/`

### 2. Get/Create Messages
**GET/POST** `/api/v1/chat/<username>/`

**POST Request Body:**
```json
{
  "content": "Message text"
}
```

---

## 🔔 Notifications Endpoints

### 1. Get Notifications
**GET** `/api/v1/notifications/?page=1&page_size=20`

### 2. Mark as Read
**POST** `/api/v1/notifications/<id>/read/`

---

## 🔍 Discovery/Search Endpoints

### 1. Search/Explore
**GET** `/api/v1/explore/?q=keyword&page=1&page_size=20`

---

## 📄 Response Format

All API responses follow this structure:

**Success:**
```json
{
  "success": true,
  "message": "Operation successful",
  "data": {...}
}
```

**Error:**
```json
{
  "success": false,
  "message": "Error message",
  "errors": {
    "field": ["Error detail"]
  }
}
```

---

## 🔒 Error Codes

- `400` - Bad Request (validation errors)
- `401` - Unauthorized (missing/invalid token)
- `403` - Forbidden (insufficient permissions)
- `404` - Not Found
- `500` - Internal Server Error

---

## 📦 Pagination

All list endpoints support pagination:

**Query Parameters:**
- `page`: Page number (default: 1)
- `page_size`: Items per page (default: 20, max: 100)

**Response:**
```json
{
  "count": 100,
  "next": "http://...?page=2",
  "previous": null,
  "results": [...]
}
```

---

## 🚀 Quick Start for Flutter

1. **Login:**
```dart
final response = await http.post(
  Uri.parse('$baseUrl/api/v1/login/'),
  headers: {'Content-Type': 'application/json'},
  body: jsonEncode({
    'username_or_email': 'user@example.com',
    'password': 'password123',
  }),
);
```

2. **Store Token:**
```dart
final data = jsonDecode(response.body)['data'];
final accessToken = data['tokens']['access'];
// Store in SharedPreferences or secure storage
```

3. **Make Authenticated Request:**
```dart
final response = await http.get(
  Uri.parse('$baseUrl/api/v1/profile/'),
  headers: {
    'Authorization': 'Bearer $accessToken',
    'Content-Type': 'application/json',
  },
);
```

---

## 📝 Notes

- All dates are in ISO 8601 format: `YYYY-MM-DD` or `YYYY-MM-DDTHH:MM:SSZ`
- Image uploads use multipart/form-data
- File URLs are absolute URLs
- JWT tokens expire after 1 day (access) and 7 days (refresh)
- Use refresh token to get new access token when expired

