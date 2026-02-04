"""
Management command to clean up stale live sessions.

A session is considered stale if:
1. It's marked as active but was created more than X hours ago (default: 12 hours)
2. It's marked as active but has no recent activity (could be extended with participant tracking)

Usage:
    # Clean up sessions older than 12 hours (default)
    python manage.py cleanup_stale_sessions
    
    # Clean up sessions older than 6 hours
    python manage.py cleanup_stale_sessions --hours=6
    
    # Dry run - show what would be cleaned without doing it
    python manage.py cleanup_stale_sessions --dry-run
    
    # Run via cron (every hour):
    # 0 * * * * cd /path/to/project && python manage.py cleanup_stale_sessions --hours=12
"""

from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from live_feed.models import LiveSession


class Command(BaseCommand):
    help = 'Clean up stale live sessions that have been active for too long'

    def add_arguments(self, parser):
        parser.add_argument(
            '--hours',
            type=int,
            default=12,
            help='Consider sessions stale if active for more than this many hours (default: 12)'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be cleaned up without actually doing it'
        )
        parser.add_argument(
            '--verbose',
            action='store_true',
            help='Show detailed information about each session'
        )

    def handle(self, *args, **options):
        hours = options['hours']
        dry_run = options['dry_run']
        verbose = options['verbose']
        
        cutoff_time = timezone.now() - timedelta(hours=hours)
        
        # Find stale sessions
        stale_sessions = LiveSession.objects.filter(
            is_active=True,
            created_at__lt=cutoff_time
        ).select_related('host', 'channel', 'director')
        
        count = stale_sessions.count()
        
        if count == 0:
            self.stdout.write(self.style.SUCCESS('No stale sessions found.'))
            return
        
        self.stdout.write(f'Found {count} stale session(s) (active for more than {hours} hours)')
        
        if verbose or dry_run:
            self.stdout.write('\nStale sessions:')
            self.stdout.write('-' * 60)
            
            for session in stale_sessions:
                channel_name = session.channel.name if session.channel else 'No channel'
                age_hours = (timezone.now() - session.created_at).total_seconds() / 3600
                
                self.stdout.write(
                    f'  ID: {session.id} | '
                    f'Title: {session.title[:30]}... | '
                    f'Host: {session.host.username} | '
                    f'Channel: {channel_name} | '
                    f'Age: {age_hours:.1f}h'
                )
            
            self.stdout.write('-' * 60)
        
        if dry_run:
            self.stdout.write(self.style.WARNING(
                f'\nDry run: Would have deactivated {count} session(s)'
            ))
            return
        
        # Deactivate stale sessions
        updated_count = stale_sessions.update(is_active=False)
        
        self.stdout.write(self.style.SUCCESS(
            f'Successfully deactivated {updated_count} stale session(s)'
        ))
        
        # Optionally notify the LiveKit room that the session has ended
        # This would require importing the LiveKit API and closing rooms
        # For now, we just mark them as inactive in the database
        # The LiveKit rooms will timeout automatically based on their settings
