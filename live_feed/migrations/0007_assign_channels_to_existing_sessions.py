# Generated migration to assign channels to existing LiveSession records

from django.db import migrations


def assign_channels_to_sessions(apps, schema_editor):
    """
    Create a default channel for each unique host and assign their sessions to it.
    """
    Channel = apps.get_model('live_feed', 'Channel')
    LiveSession = apps.get_model('live_feed', 'LiveSession')
    User = apps.get_model('auth', 'User')
    
    # Get all sessions without channels
    sessions_without_channels = LiveSession.objects.filter(channel__isnull=True)
    
    if not sessions_without_channels.exists():
        return
    
    # Get the highest unique_number to start from
    last_channel = Channel.objects.order_by('-unique_number').first()
    next_number = (last_channel.unique_number + 1) if last_channel else 1000
    
    # Group sessions by host
    hosts_with_sessions = {}
    for session in sessions_without_channels:
        host_id = session.host_id
        if host_id not in hosts_with_sessions:
            hosts_with_sessions[host_id] = []
        hosts_with_sessions[host_id].append(session)
    
    # Create a channel for each host and assign their sessions
    for host_id, sessions in hosts_with_sessions.items():
        try:
            host = User.objects.get(id=host_id)
            # Create a default channel for this host with unique number
            channel = Channel.objects.create(
                name=f"{host.username}'s Channel",
                owner=host,
                unique_number=next_number,
                description="Auto-created channel for existing sessions"
            )
            next_number += 1
            # Assign all sessions from this host to the channel
            for session in sessions:
                session.channel = channel
                session.save(update_fields=['channel'])
        except User.DoesNotExist:
            # If host doesn't exist, skip
            continue


def reverse_assign_channels(apps, schema_editor):
    """
    Reverse migration - set channel to None (but this won't work if field becomes non-nullable)
    """
    # This is a one-way migration
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('live_feed', '0006_channel_livesession_channel'),
    ]

    operations = [
        migrations.RunPython(assign_channels_to_sessions, reverse_assign_channels),
    ]

