"""
Test script to verify Cloudinary upload flow
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'socialnet.settings')
django.setup()

from django.conf import settings
from media_storage.models import CloudinaryMedia
from normal_feed.models import NormalPost

print("=" * 60)
print("CLOUDINARY UPLOAD DIAGNOSTIC")
print("=" * 60)

# Check settings
print(f"\n1. Cloudinary Settings:")
print(f"   Cloud Name: {settings.CLOUDINARY_CLOUD_NAME}")
print(f"   API Key Set: {bool(settings.CLOUDINARY_API_KEY)}")
print(f"   Presets: {getattr(settings, 'CLOUDINARY_UPLOAD_PRESETS', {})}")

# Check recent uploads
print(f"\n2. Recent CloudinaryMedia objects:")
recent_media = CloudinaryMedia.objects.order_by('-created_at')[:5]
if recent_media:
    for media in recent_media:
        print(f"   - ID: {media.id}, URL: {media.secure_url[:60]}...")
else:
    print("   No media found!")

# Check posts with cloudinary images
print(f"\n3. Recent posts with Cloudinary images:")
recent_posts = NormalPost.objects.filter(cloudinary_image__isnull=False).order_by('-created_at')[:5]
if recent_posts:
    for post in recent_posts:
        print(f"   - Post ID: {post.id}, URL: {post.get_image_url()[:60]}...")
else:
    print("   No posts with Cloudinary images found!")

print("\n" + "=" * 60)
print("If you see media objects but no posts, the upload works")
print("but posts aren't being linked properly.")
print("=" * 60)
