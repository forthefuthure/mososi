# Generated manually on 2026-02-06

from django.db import migrations, models
import uuid


def populate_uuids(apps, schema_editor):
    """Generate unique UUIDs for existing records."""
    Channel = apps.get_model('live_feed', 'Channel')
    LiveSession = apps.get_model('live_feed', 'LiveSession')
    
    for channel in Channel.objects.all():
        channel.uuid = uuid.uuid4()
        channel.save(update_fields=['uuid'])
    
    for session in LiveSession.objects.all():
        session.uuid = uuid.uuid4()
        session.save(update_fields=['uuid'])


class Migration(migrations.Migration):
    dependencies = [
        ('live_feed', '0009_channel_camera_operators_alter_livesession_channel'),
    ]

    operations = [
        # Step 1: Add UUID fields with null=True
        migrations.AddField(
            model_name='channel',
            name='uuid',
            field=models.UUIDField(null=True, editable=False, db_index=True),
        ),
        migrations.AddField(
            model_name='livesession',
            name='uuid',
            field=models.UUIDField(null=True, editable=False, db_index=True),
        ),
        # Step 2: Populate UUIDs for existing records
        migrations.RunPython(populate_uuids, reverse_code=migrations.RunPython.noop),
        # Step 3: Alter fields to be non-null and unique
        migrations.AlterField(
            model_name='channel',
            name='uuid',
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True),
        ),
        migrations.AlterField(
            model_name='livesession',
            name='uuid',
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True),
        ),
    ]
