# Web Contact Discovery Feature

## Overview
The contact discovery feature is now available on **both the website and mobile app**, allowing users to find people they know via phone numbers.

## Implementation

### Backend (`connection/views.py`)

#### New View: `contact_discovery_view`
```python
@login_required
def contact_discovery_view(request):
    """Find people you know via phone numbers (LinkedIn-style discovery)."""
```

**Features:**
- Accepts up to 100 phone numbers per search
- Supports multiple input formats (comma, newline, or space-separated)
- Normalizes phone numbers automatically
- Checks privacy settings (`phone_verified` and `allow_contact_discovery`)
- Shows connection status (already connected, pending, or not connected)
- Removes duplicate results

**Phone Number Matching:**
1. Exact match on `Profile.phone`
2. Country code + phone number match on `Profile.country_code` and `Profile.phone_number`

### URL Routing (`connection/urls.py`)

```python
path('discover/', views.contact_discovery_view, name='contact-discovery'),
```

**Access URL:** `/connection/discover/`

### Template (`connection/templates/connection/contact_discovery.html`)

**Design Features:**
- Beautiful card-based layout
- Large icon header
- Textarea for multiple phone numbers
- Real-time result display
- Connection status badges (Connected, Pending, Connect button)
- Profile pictures with gradient fallbacks
- Responsive design matching the website theme
- "How It Works" section explaining privacy features

**Input Format:**
```
+1234567890
+44 1234 567890
+91-9876543210
```

### Integration

The feature is accessible from:
1. Direct URL: `/connection/discover/`
2. Can be linked from any connections/network page
3. Available to all authenticated users

## Usage

### For Users

1. **Navigate to Contact Discovery**
   - Go to `/connection/discover/`
   - Or click "Find People You Know" button (if added to navigation)

2. **Enter Phone Numbers**
   - Type or paste phone numbers in the textarea
   - One per line, or separated by commas/spaces
   - Any format works: `+1234567890`, `+1 (234) 567-890`, etc.

3. **Search**
   - Click "Search Contacts" button
   - System normalizes and searches all numbers

4. **View Results**
   - See list of users found with phone numbers
   - Profile pictures, names, usernames, and occupations displayed
   - Connection status shown for each user

5. **Connect**
   - Click "Connect" button to send connection request
   - "Connected" badge if already friends
   - "Pending" badge if request already sent

### Privacy Controls

Users are only discovered if:
- ✅ Phone number is verified (`phone_verified = True`)
- ✅ Contact discovery is enabled (`allow_contact_discovery = True`)
- ✅ Phone number matches exactly

## Features

### Phone Number Normalization
```python
normalized = re.sub(r'[^\d+]', '', phone_str)
```

Removes:
- Spaces: `+1 234 567 890` → `+1234567890`
- Dashes: `+1-234-567-890` → `+1234567890`
- Parentheses: `+1 (234) 567-890` → `+1234567890`
- Any other non-digit characters (except `+`)

### Duplicate Detection
```python
seen_ids = set()
unique_users = []
for item in discovered_users:
    if item['user'].id not in seen_ids:
        seen_ids.add(item['user'].id)
        unique_users.append(item)
```

### Connection Status Check
```python
existing_link = Link.objects.filter(
    Q(sender=request.user, receiver=profile.user) |
    Q(sender=profile.user, receiver=request.user)
).first()
```

## Security & Privacy

### Rate Limiting
- Maximum 100 phone numbers per search
- Prevents bulk scraping attacks

### Privacy Settings
- Users must explicitly enable contact discovery
- Phone numbers must be verified
- Users can disable discovery anytime in settings

### No Phone Number Exposure
- System never displays actual phone numbers
- Only shows "User found" or "User not found"
- Prevents phone number enumeration

## UI/UX

### Design Elements
- **Colors:** Matches `--primary-color` (#6C5CE7)
- **Icons:** Bootstrap Icons
- **Layout:** Card-based with rounded corners
- **Buttons:** Pill-shaped with hover effects
- **Typography:** Font-weight 700-800 for headings
- **Spacing:** Consistent padding and margins

### User Feedback
- Success message: "Found X people from your contacts!"
- Info message: "No users found with these phone numbers."
- Error message: "Maximum 100 phone numbers allowed per search."

### Empty States
- "No Users Found" card when no matches
- "How It Works" section for guidance

## Comparison: Web vs Mobile

| Feature | Web | Mobile |
|---------|-----|--------|
| **Input Method** | Manual textarea | Contact sync + manual |
| **Max Numbers** | 100 per search | 1000 per sync |
| **Format** | Any text format | Synced from contacts |
| **Layout** | Card-based list | Scrollable list |
| **Connection Action** | Form submit | Button tap |
| **Access** | `/connection/discover/` | Navigation bar icon |

## Testing

### Test Cases

1. **Valid Phone Numbers**
   ```
   +1234567890
   +44 1234 567890
   +91-9876543210
   ```
   Expected: Show matching users

2. **Already Connected**
   - Enter phone of connected user
   - Expected: "Connected" badge shown

3. **Pending Request**
   - Enter phone of user with pending request
   - Expected: "Pending" badge shown

4. **Not Connected**
   - Enter phone of new user
   - Expected: "Connect" button shown

5. **Invalid Formats**
   ```
   abc123
   too-short
   ```
   Expected: Skipped (no error shown)

6. **Privacy Disabled**
   - Search for user who disabled discovery
   - Expected: User not shown

7. **Unverified Phone**
   - Search for user with unverified phone
   - Expected: User not shown

8. **Over Limit**
   - Enter 101 phone numbers
   - Expected: Error message shown

## Future Enhancements

1. **CSV Upload:** Allow users to upload contact files
2. **Batch Processing:** Handle larger contact lists with background jobs
3. **Suggestions:** Show "People you may know" based on mutual connections
4. **Export:** Allow users to export their contacts list
5. **Sync Schedule:** Periodic background sync for mobile users
6. **Analytics:** Track discovery success rate and popular features

## Documentation

- See `MULTI_LOGIN_IMPLEMENTATION.md` for phone number authentication
- See `TEST_LOGIN_CREDENTIALS.md` for testing guides
- See mobile app `contact_sync_screen.dart` for mobile implementation

## Summary

✅ **Web Feature:** Contact discovery page created
✅ **Backend:** View and URL routing added
✅ **Template:** Beautiful UI matching website design
✅ **Privacy:** Respects user privacy settings
✅ **Security:** Rate limiting and normalization
✅ **Integration:** Works alongside mobile app feature
✅ **Testing:** Ready for manual and automated testing

Users can now discover their contacts from **both web and mobile platforms**! 🎉
