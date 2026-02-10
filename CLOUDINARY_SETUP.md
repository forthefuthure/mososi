# Cloudinary Upload Presets Setup Guide

## Overview
This guide explains how to set up Cloudinary upload presets for different types of media uploads in your Mososi application.

## What Are Upload Presets?

Upload presets are configurations in Cloudinary that define:
- Which folder to upload to
- Allowed file formats
- Maximum file sizes
- Transformations to apply
- Whether uploads are signed or unsigned

## Setup Options

### Option 1: Single Preset (Simplest)
Use one preset for all uploads.

**Cloudinary Dashboard Steps:**
1. Go to Settings → Upload → Upload presets
2. Click "Add upload preset"
3. Configure:
   - **Preset name**: `mososi_unsigned`
   - **Signing Mode**: **Unsigned** (allows direct browser uploads)
   - **Folder**: `uploads`
   - **Allowed formats**: `jpg,png,jpeg,webp,gif,mp4,mov,webm,mp3,wav,ogg`
   - **Max file size**: `100000000` (100MB)
4. Save the preset

**Railway Environment Variables:**
```bash
CLOUDINARY_UPLOAD_PRESET=mososi_unsigned
```

### Option 2: Multiple Presets (Recommended)
Create separate presets for different purposes.

**Benefits:**
- Different size limits for different media types
- Better organization in Cloudinary dashboard
- Separate quotas/limits per media type

**Presets to Create:**

#### 1. Posts Preset (`mososi_posts`)
For post images and videos:
- **Folder**: `posts`
- **Allowed formats**: `jpg,png,jpeg,webp,gif,mp4,mov,webm`
- **Max file size**: `100000000` (100MB)
- **Transformation**: `q_auto:good,f_auto` (auto quality and format)

#### 2. Chat Preset (`mososi_chat`)
For chat attachments:
- **Folder**: `chat`
- **Allowed formats**: `jpg,png,jpeg,webp,gif,mp3,wav,ogg,pdf,doc,docx`
- **Max file size**: `25000000` (25MB)
- **Transformation**: `q_auto:good,f_auto/w_1920,h_1920,c_limit` (limit image size)

#### 3. Audio Preset (`mososi_audio`)
For audio messages:
- **Folder**: `audio`
- **Allowed formats**: `mp3,wav,ogg,m4a,webm`
- **Max file size**: `50000000` (50MB)

#### 4. Profile Preset (`mososi_profile`)
For profile pictures:
- **Folder**: `profile_pictures`
- **Allowed formats**: `jpg,png,jpeg,webp`
- **Max file size**: `5242880` (5MB)
- **Transformation**: `w_500,h_500,c_fill,g_face` (crop to face)

#### 5. Cover Preset (`mososi_cover`)
For cover photos:
- **Folder**: `cover_photos`
- **Allowed formats**: `jpg,png,jpeg,webp`
- **Max file size**: `10485760` (10MB)
- **Transformation**: `w_1500,h_500,c_fill` (banner size)

**Railway Environment Variables:**
```bash
# Use the same preset for everything (fallback)
CLOUDINARY_UPLOAD_PRESET=mososi_unsigned

# OR use different presets for different purposes
CLOUDINARY_UPLOAD_PRESET_POSTS=mososi_posts
CLOUDINARY_UPLOAD_PRESET_CHAT=mososi_chat
CLOUDINARY_UPLOAD_PRESET_AUDIO=mososi_audio
CLOUDINARY_UPLOAD_PRESET_PROFILE=mososi_profile
CLOUDINARY_UPLOAD_PRESET_COVER=mososi_cover
```

## How It Works

### With Presets (Unsigned Uploads)
1. Client requests upload signature from your server
2. Server returns: signature, timestamp, api_key, cloud_name, **upload_preset**
3. Client uploads directly to Cloudinary using the preset
4. Cloudinary validates the file against preset rules
5. Cloudinary returns the uploaded file URL
6. Client sends metadata to your server to save in database

### Without Presets (Signed Uploads - Current Setup)
1. Client requests upload signature from your server
2. Server generates signature using API secret
3. Client uploads to Cloudinary with signature
4. Cloudinary validates the signature
5. Cloudinary returns the uploaded file URL
6. Client sends metadata to your server to save in database

## Testing Your Setup

After deploying, test the configuration:

### 1. Test Cloudinary Connection
```bash
python manage.py test_cloudinary
```

### 2. Test via API Endpoint
Visit (as staff user): `https://your-domain.com/media/test-connection/`

### 3. Check Browser Console
When uploading an image, check browser console for:
- Network requests to `/media/upload/signature/`
- Response containing upload params
- Any JavaScript errors

### 4. Check Server Logs
```bash
railway logs
```

Look for:
- "Generated upload signature for user X"
- "Created CloudinaryMedia record Y"

## Troubleshooting

### "Upload preset not found" Error
- Make sure the preset name matches exactly (case-sensitive)
- Check that the preset is created in the correct Cloudinary account
- Verify `CLOUDINARY_CLOUD_NAME` matches the account where preset exists

### "Invalid signature" Error
- For signed uploads: Check that `CLOUDINARY_API_SECRET` is correct
- For unsigned uploads: Make sure preset is set to "Unsigned" mode

### Images Not Showing
- Check browser console for 404 errors on image URLs
- Verify CloudinaryMedia records are being created in database
- Check that `secure_url` is being saved correctly

### File Too Large Error
- Adjust max file size in the upload preset
- Update `max_file_size` in the frontend validation

## Migration Notes

If you're switching from signed to unsigned uploads:

1. ✅ Create upload presets in Cloudinary
2. ✅ Add `CLOUDINARY_UPLOAD_PRESET` to Railway environment variables
3. ✅ Deploy the updated code
4. ✅ Test uploads in production
5. ✅ Monitor logs for any issues

**No database migration needed!** The code automatically uses presets when available.

## Security Considerations

### Unsigned Uploads (with presets)
- ✅ Good for direct browser uploads
- ⚠️ Anyone can upload if they know the preset name
- ✅ Use folder restrictions in preset to limit access
- ✅ Set max file size limits
- ✅ Restrict allowed file formats

### Signed Uploads (without presets)
- ✅ More secure (requires valid signature)
- ✅ Server controls all upload parameters
- ⚠️ Slightly more server load (signature generation)
- ✅ Recommended for sensitive uploads

## Recommended Setup for Production

For a production app with different needs:

```bash
# Use signed uploads for most things (more secure)
# Don't set CLOUDINARY_UPLOAD_PRESET

# Only use unsigned preset for chat (frequent uploads)
CLOUDINARY_UPLOAD_PRESET_CHAT=mososi_chat_unsigned
```

This gives you:
- Security for profile pictures and posts (signed)
- Speed for chat attachments (unsigned)

## Additional Resources

- [Cloudinary Upload Presets Documentation](https://cloudinary.com/documentation/upload_presets)
- [Cloudinary Unsigned Uploads](https://cloudinary.com/documentation/upload_images#unsigned_upload)
- [Cloudinary Signed Uploads](https://cloudinary.com/documentation/upload_images#signed_upload)

## Support

If you encounter issues:
1. Check Railway logs: `railway logs`
2. Run diagnostics: `python manage.py test_cloudinary`
3. Check Cloudinary dashboard for upload activity
4. Verify environment variables are set correctly
