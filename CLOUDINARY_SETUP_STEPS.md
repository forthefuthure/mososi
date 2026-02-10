# Cloudinary Upload Presets - Step-by-Step Setup

## What You Need to Do RIGHT NOW

Follow these exact steps to fix your broken picture uploads.

---

## Step 1: Log into Cloudinary Dashboard

1. Go to: https://cloudinary.com/console
2. Log in with your account
3. Make sure you're in the correct cloud (check the cloud name matches your Railway env var)

---

## Step 2: Create Your First Upload Preset (For Posts)

This is the MOST IMPORTANT preset - it will fix your broken post images.

1. In Cloudinary dashboard, click **"Settings"** (gear icon, top right)
2. Click **"Upload"** tab
3. Scroll down to **"Upload presets"** section
4. Click **"Add upload preset"** button

### Configure the preset:

| Field | Value | Why |
|-------|-------|-----|
| **Upload preset name** | `mososi_posts` | This exact name |
| **Signing Mode** | **Unsigned** ⚠️ | Allows direct browser uploads |
| **Folder** | `posts` | Organizes uploads |
| **Unique filename** | ✅ Checked | Prevents overwrites |
| **Overwrite** | ❌ Unchecked | Keep old versions |
| **Invalidate version** | ❌ Unchecked | Don't need this |
| **Display name** | (leave empty) | |

### Allowed formats (VERY IMPORTANT):
```
jpg,png,jpeg,webp,gif,mp4,mov,webm
```

### Max file size:
```
100000000
```
(This is 100MB in bytes)

### Eager transformations (for images):
```
q_auto:good,f_auto
```
(This auto-optimizes quality and format)

5. Click **"Save"** button

✅ **Preset created!** Copy the name: `mososi_posts`

---

## Step 3: Create Preset for Chat Attachments

1. Click **"Add upload preset"** again

### Configure:

| Field | Value |
|-------|-------|
| **Upload preset name** | `mososi_chat` |
| **Signing Mode** | **Unsigned** |
| **Folder** | `chat` |
| **Unique filename** | ✅ Checked |

### Allowed formats:
```
jpg,png,jpeg,webp,gif,mp3,wav,ogg,pdf,doc,docx,txt
```

### Max file size:
```
25000000
```
(25MB - good for chat files)

### Eager transformations (images only):
```
w_1920,h_1920,c_limit,q_auto:good,f_auto
```
(Limits large images to 1920px)

2. Click **"Save"**

✅ **Second preset done!**

---

## Step 4: Create Preset for Audio Messages

1. Click **"Add upload preset"**

### Configure:

| Field | Value |
|-------|-------|
| **Upload preset name** | `mososi_audio` |
| **Signing Mode** | **Unsigned** |
| **Folder** | `audio` |
| **Unique filename** | ✅ Checked |

### Allowed formats (audio only):
```
mp3,wav,ogg,m4a,webm
```

### Max file size:
```
50000000
```
(50MB for longer voice messages)

### Eager transformations:
```
(leave empty - no transformations needed for audio)
```

2. Click **"Save"**

✅ **Audio preset done!**

---

## Step 5: Create Preset for Profile Pictures

1. Click **"Add upload preset"**

### Configure:

| Field | Value |
|-------|-------|
| **Upload preset name** | `mososi_profile` |
| **Signing Mode** | **Unsigned** |
| **Folder** | `profile_pictures` |
| **Unique filename** | ✅ Checked |

### Allowed formats:
```
jpg,png,jpeg,webp
```

### Max file size:
```
5242880
```
(5MB - profile pics should be small)

### Eager transformations (FACE DETECTION!):
```
w_500,h_500,c_fill,g_face
```
(This crops to 500x500, focusing on the face)

2. Click **"Save"**

✅ **Profile preset done!**

---

## Step 6: Create Preset for Cover Photos

1. Click **"Add upload preset"**

### Configure:

| Field | Value |
|-------|-------|
| **Upload preset name** | `mososi_cover` |
| **Signing Mode** | **Unsigned** |
| **Folder** | `cover_photos` |
| **Unique filename** | ✅ Checked |

### Allowed formats:
```
jpg,png,jpeg,webp
```

### Max file size:
```
10485760
```
(10MB)

### Eager transformations (banner size):
```
w_1500,h_500,c_fill
```
(Crops to 1500x500 banner)

2. Click **"Save"**

✅ **All presets created!**

---

## Step 7: Add Environment Variables to Railway

1. Go to your Railway dashboard: https://railway.app
2. Select your Mososi project
3. Go to **"Variables"** tab
4. Add these variables:

```bash
# REQUIRED - This is your fallback preset
CLOUDINARY_UPLOAD_PRESET=mososi_posts

# OPTIONAL - Specific presets (uses fallback if not set)
CLOUDINARY_UPLOAD_PRESET_POSTS=mososi_posts
CLOUDINARY_UPLOAD_PRESET_CHAT=mososi_chat
CLOUDINARY_UPLOAD_PRESET_AUDIO=mososi_audio
CLOUDINARY_UPLOAD_PRESET_PROFILE=mososi_profile
CLOUDINARY_UPLOAD_PRESET_COVER=mososi_cover
```

5. Click **"Deploy"** to restart with new variables

---

## Step 8: Deploy Your Code

1. Deploy your updated code to Railway:
```bash
git add .
git commit -m "Add Cloudinary upload preset support"
git push origin main
```

2. Railway will automatically deploy

---

## Step 9: Test Everything

### Test 1: Check Connection
```bash
railway run python manage.py test_cloudinary
```

You should see:
```
Cloud Name: your_cloud_name
API Key Set: Yes
API Secret Set: Yes
Configured: Yes
Ping Test: Success
Status: ok

Cloudinary is properly configured!
```

### Test 2: Create a Post with Image
1. Open your app in browser
2. Create a new post
3. Upload an image
4. Check browser console (F12 → Console)
   - Should see successful upload
   - No red errors
5. Check the post displays the image correctly

### Test 3: Check Server Logs
```bash
railway logs
```

Look for:
- "Generated upload signature for user X"
- "Created CloudinaryMedia record Y"
- "Successfully generated upload signature"

---

## If Something Goes Wrong

### Error: "Upload preset not found"
**Fix**: Check preset name matches exactly (case-sensitive)

### Error: "Invalid signature"
**Fix**: Make sure preset is set to **"Unsigned"** mode

### Images still broken after upload
**Fix**: Check browser console for JavaScript errors

### Server says "Cloudinary not configured"
**Fix**: Check Railway environment variables are set correctly

---

## What Each Preset Does

| Preset | Used For | Folder | Max Size | Special Feature |
|--------|----------|--------|----------|----------------|
| `mososi_posts` | Post images/videos | `posts/` | 100MB | Auto-optimization |
| `mososi_chat` | Chat files | `chat/` | 25MB | Multiple formats |
| `mososi_audio` | Voice messages | `audio/` | 50MB | Audio only |
| `mososi_profile` | Profile pics | `profile_pictures/` | 5MB | Face detection crop |
| `mososi_cover` | Cover photos | `cover_photos/` | 10MB | Banner crop |

---

## Shortcut: Use Just ONE Preset

If you don't want to create 5 presets, just create ONE:

1. Create preset named: `mososi_default`
2. Set all environment variables to the same value:
```bash
CLOUDINARY_UPLOAD_PRESET=mososi_default
CLOUDINARY_UPLOAD_PRESET_POSTS=mososi_default
CLOUDINARY_UPLOAD_PRESET_CHAT=mososi_default
CLOUDINARY_UPLOAD_PRESET_AUDIO=mososi_default
CLOUDINARY_UPLOAD_PRESET_PROFILE=mososi_default
CLOUDINARY_UPLOAD_PRESET_COVER=mososi_default
```

This works fine but you lose:
- Different size limits per type
- Special transformations (like face detection)
- Better organization

---

## Done! 🎉

Your image uploads should now work perfectly!

If you still have issues:
1. Check Railway logs: `railway logs`
2. Check browser console for JavaScript errors
3. Run diagnostic: `python manage.py test_cloudinary`
4. Make sure all 5 presets are created in Cloudinary
