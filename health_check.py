#!/usr/bin/env python
"""
Health check script for Railway deployment
Tests PostgreSQL and Redis connections
"""
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'socialnet.settings')
sys.path.insert(0, '/app')
django.setup()

from django.db import connections
from django.core.cache import cache
from django.conf import settings

def check_postgresql():
    """Test PostgreSQL connection"""
    try:
        with connections['default'].cursor() as cursor:
            cursor.execute("SELECT version();")
            version = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM auth_user;")
            user_count = cursor.fetchone()[0]
            return {
                'status': '✅ CONNECTED',
                'version': version.split()[1],
                'users_in_db': user_count
            }
    except Exception as e:
        return {
            'status': '❌ FAILED',
            'error': str(e)
        }

def check_redis():
    """Test Redis connection"""
    try:
        # Try to set and get a test value
        cache.set('health_check', 'OK', timeout=10)
        value = cache.get('health_check')
        
        if value == 'OK':
            return {
                'status': '✅ CONNECTED',
                'test_value': value,
                'backend': settings.CACHES['default']['BACKEND'] if hasattr(settings, 'CACHES') else 'channels_redis'
            }
        else:
            return {
                'status': '⚠️ WARNING',
                'message': 'Cache test value mismatch'
            }
    except Exception as e:
        return {
            'status': '❌ FAILED',
            'error': str(e)
        }

def check_channel_layers():
    """Test Redis Channel Layers (for WebSockets)"""
    try:
        from channels.layers import get_channel_layer
        channel_layer = get_channel_layer()
        
        # Try to send a test message
        import asyncio
        async def test_channel():
            await channel_layer.send('test-channel', {'type': 'test.message', 'text': 'OK'})
            message = await channel_layer.receive('test-channel')
            return message
        
        # Run async test
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(test_channel())
        loop.close()
        
        return {
            'status': '✅ CONNECTED',
            'backend': settings.CHANNEL_LAYERS['default']['BACKEND'].split('.')[-1],
            'test_message': result.get('text', 'N/A')
        }
    except Exception as e:
        return {
            'status': '❌ FAILED',
            'error': str(e)
        }

if __name__ == '__main__':
    print("=" * 60)
    print("MOSOSI HEALTH CHECK")
    print("=" * 60)
    
    print("\n📊 PostgreSQL Database:")
    pg_result = check_postgresql()
    for key, value in pg_result.items():
        print(f"  {key}: {value}")
    
    print("\n⚡ Redis Cache:")
    redis_result = check_redis()
    for key, value in redis_result.items():
        print(f"  {key}: {value}")
    
    print("\n🔴 Redis Channel Layers (WebSockets):")
    channel_result = check_channel_layers()
    for key, value in channel_result.items():
        print(f"  {key}: {value}")
    
    print("\n" + "=" * 60)
    
    # Exit with error code if any service failed
    if 'FAILED' in [pg_result['status'], redis_result['status'], channel_result['status']]:
        print("❌ Some services are not working properly!")
        sys.exit(1)
    else:
        print("✅ All services are operational!")
        sys.exit(0)
