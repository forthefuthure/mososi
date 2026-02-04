# Mososi Social Platform - Railway Deployment Guide

## Overview

This guide will help you deploy Mososi to Railway.app for free. The deployment includes:
- Django app with WebSocket support (Daphne ASGI server)
- PostgreSQL database
- Redis for real-time features (chat, notifications)
- Cloudinary for media storage
- LiveKit for live video streaming

## Prerequisites

1. **GitHub Account** - Your code needs to be in a GitHub repository
2. **Railway Account** - Sign up at https://railway.app (use GitHub to sign in)
3. **Cloudinary Account** - Sign up at https://cloudinary.com (free tier)
4. **LiveKit Account** - Already configured in your project

## Step-by-Step Deployment

### Step 1: Push Code to GitHub

```bash
# Initialize git if not already done
git init

# Add all files
git add .

# Commit
git commit -m "Prepare for Railway deployment"

# Add your GitHub repository as remote
git remote add origin https://github.com/YOUR_USERNAME/mososi.git

# Push to GitHub
git push -u origin main
```

### Step 2: Create Cloudinary Account

1. Go to https://cloudinary.com/users/register_free
2. Sign up for a free account
3. Go to Dashboard and note down:
   - Cloud Name
   - API Key
   - API Secret

### Step 3: Create Railway Project

1. Go to https://railway.app
2. Click "Start a New Project"
3. Select "Deploy from GitHub repo"
4. Authorize Railway to access your GitHub
5. Select your Mososi repository
6. Railway will detect the Dockerfile and start building

### Step 4: Add PostgreSQL Database

1. In your Railway project dashboard, click "+ New"
2. Select "Database" → "Add PostgreSQL"
3. Railway will automatically add `DATABASE_URL` to your environment

### Step 5: Add Redis

1. Click "+ New" again
2. Select "Database" → "Add Redis"
3. Railway will automatically add `REDIS_URL` to your environment

### Step 6: Configure Environment Variables

Click on your web service, go to "Variables" tab, and add:

| Variable | Value | Description |
|----------|-------|-------------|
| `SECRET_KEY` | (generate new) | Django secret key |
| `DEBUG` | `False` | Disable debug mode |
| `ALLOWED_HOSTS` | `*.railway.app,*.up.railway.app` | Allowed domains |
| `CSRF_TRUSTED_ORIGINS` | `https://*.railway.app,https://*.up.railway.app` | CSRF origins |
| `LIVEKIT_URL` | `wss://livefeed-4vx3ucgk.livekit.cloud` | Your LiveKit URL |
| `LIVEKIT_API_KEY` | `APIJguy8rTes7Je` | LiveKit API key |
| `LIVEKIT_API_SECRET` | `(your secret)` | LiveKit secret |
| `CLOUDINARY_CLOUD_NAME` | `(from Cloudinary)` | Cloudinary cloud name |
| `CLOUDINARY_API_KEY` | `(from Cloudinary)` | Cloudinary API key |
| `CLOUDINARY_API_SECRET` | `(from Cloudinary)` | Cloudinary secret |

**Generate a new SECRET_KEY:**
```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

### Step 7: Deploy

1. Railway will auto-deploy when you push to GitHub
2. Or click "Deploy" manually in the Railway dashboard
3. Wait for the build to complete (2-5 minutes)

### Step 8: Run Migrations & Create Superuser

Open Railway's CLI or use the web terminal:

```bash
# Install Railway CLI (optional)
npm install -g @railway/cli

# Login to Railway
railway login

# Link to your project
railway link

# Run migrations
railway run python manage.py migrate

# Create superuser
railway run python manage.py createsuperuser
```

### Step 9: Access Your App

1. Go to your Railway project dashboard
2. Click on your web service
3. Click "Settings" → "Domains"
4. Generate a domain or add a custom one
5. Your app is now live at `https://your-app.up.railway.app`

## Post-Deployment Tasks

### Clean Up Stale Sessions
Set up a cron job to run periodically:
```bash
railway run python manage.py cleanup_stale_sessions --hours=12
```

### Monitor Logs
```bash
railway logs -f
```

### View Database
```bash
railway connect postgres
```

## Environment Variables Reference

| Variable | Required | Description |
|----------|----------|-------------|
| `SECRET_KEY` | Yes | Django secret key (generate unique one) |
| `DEBUG` | Yes | Set to `False` in production |
| `DATABASE_URL` | Auto | PostgreSQL connection (auto-provided by Railway) |
| `REDIS_URL` | Auto | Redis connection (auto-provided by Railway) |
| `ALLOWED_HOSTS` | Yes | Comma-separated list of domains |
| `CSRF_TRUSTED_ORIGINS` | Yes | Comma-separated list of https:// origins |
| `LIVEKIT_URL` | Yes | LiveKit server URL |
| `LIVEKIT_API_KEY` | Yes | LiveKit API key |
| `LIVEKIT_API_SECRET` | Yes | LiveKit API secret |
| `CLOUDINARY_CLOUD_NAME` | Prod | Cloudinary cloud name |
| `CLOUDINARY_API_KEY` | Prod | Cloudinary API key |
| `CLOUDINARY_API_SECRET` | Prod | Cloudinary API secret |

## Troubleshooting

### Build Fails
- Check Railway logs for errors
- Ensure all dependencies are in `requirements.txt`
- Verify Dockerfile syntax

### Database Connection Error
- Wait for PostgreSQL to fully provision
- Check `DATABASE_URL` is set correctly

### WebSocket Not Working
- Ensure Redis is provisioned and `REDIS_URL` is set
- Check that Daphne is running (not Gunicorn)

### Static Files Not Loading
- Verify `collectstatic` ran during build
- Check WhiteNoise middleware is in settings

### Media Uploads Failing
- Verify Cloudinary credentials are correct
- Check Cloudinary dashboard for errors

## Cost Estimate

| Service | Free Tier |
|---------|-----------|
| Railway | $5/month credit |
| Cloudinary | 25GB storage, 25GB bandwidth |
| LiveKit | 50 participants, 1000 min/month |

**Total: $0-5/month** (within free tiers for small-medium traffic)

## Scaling Up

When you need more resources:

1. **Upgrade Railway Plan** - Get more compute and memory
2. **Add More Workers** - Scale horizontally
3. **Use CDN** - Cloudflare for static assets
4. **Database Pooling** - PgBouncer for connection pooling

## Support

- Railway Docs: https://docs.railway.app
- Django Channels Docs: https://channels.readthedocs.io
- LiveKit Docs: https://docs.livekit.io
- Cloudinary Docs: https://cloudinary.com/documentation
