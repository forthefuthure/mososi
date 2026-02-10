"""
Management command to test Cloudinary configuration.

Usage:
    python manage.py test_cloudinary
"""

from django.core.management.base import BaseCommand
from media_storage import cloudinary_utils


class Command(BaseCommand):
    help = 'Test Cloudinary connection and configuration'

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE('Testing Cloudinary connection...'))
        self.stdout.write('=' * 50)
        
        result = cloudinary_utils.test_cloudinary_connection()
        
        self.stdout.write(f"Cloud Name: {result['cloud_name']}")
        self.stdout.write(f"API Key Set: {'Yes' if result['api_key_set'] else 'No'}")
        self.stdout.write(f"API Secret Set: {'Yes' if result['api_secret_set'] else 'No'}")
        self.stdout.write(f"Configured: {'Yes' if result['configured'] else 'No'}")
        
        if result['ping_test']:
            self.stdout.write(f"Ping Test: {result['ping_test']}")
        if result.get('status'):
            self.stdout.write(f"Status: {result['status']}")
        
        if result['error']:
            self.stdout.write(self.style.ERROR(f"Error: {result['error']}"))
            return
        
        if result['configured'] and result['ping_test'] == 'Success':
            self.stdout.write(self.style.SUCCESS('\nCloudinary is properly configured!'))
        else:
            self.stdout.write(self.style.WARNING('\nCloudinary configuration has issues.'))
            self.stdout.write(self.style.WARNING('Make sure to set these environment variables:'))
            self.stdout.write(self.style.WARNING('  - CLOUDINARY_CLOUD_NAME'))
            self.stdout.write(self.style.WARNING('  - CLOUDINARY_API_KEY'))
            self.stdout.write(self.style.WARNING('  - CLOUDINARY_API_SECRET'))
