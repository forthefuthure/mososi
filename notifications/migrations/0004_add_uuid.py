# Generated manually on 2026-02-06

from django.db import migrations, models
import uuid


def populate_uuid(apps, schema_editor):
    """Generate unique UUIDs for existing records."""
    Notification = apps.get_model('notifications', 'Notification')
    
    for notification in Notification.objects.all():
        notification.uuid = uuid.uuid4()
        notification.save(update_fields=['uuid'])


class Migration(migrations.Migration):
    dependencies = [
        ('notifications', '0003_alter_notification_is_read_and_more'),
    ]

    operations = [
        # Step 1: Add UUID field with null=True
        migrations.AddField(
            model_name='notification',
            name='uuid',
            field=models.UUIDField(null=True, editable=False, db_index=True),
        ),
        # Step 2: Populate UUIDs for existing records
        migrations.RunPython(populate_uuid, reverse_code=migrations.RunPython.noop),
        # Step 3: Alter field to be non-null and unique
        migrations.AlterField(
            model_name='notification',
            name='uuid',
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True),
        ),
    ]
