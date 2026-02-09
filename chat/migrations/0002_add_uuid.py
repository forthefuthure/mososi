# Generated manually on 2026-02-06

from django.db import migrations, models
import uuid


def populate_uuids(apps, schema_editor):
    """Generate unique UUIDs for existing records."""
    ChatMessage = apps.get_model('chat', 'ChatMessage')
    
    for msg in ChatMessage.objects.all():
        msg.uuid = uuid.uuid4()
        msg.save(update_fields=['uuid'])


class Migration(migrations.Migration):
    dependencies = [
        ('chat', '0001_initial'),
    ]

    operations = [
        # Step 1: Add UUID field with null=True
        migrations.AddField(
            model_name='chatmessage',
            name='uuid',
            field=models.UUIDField(null=True, editable=False, db_index=True),
        ),
        # Step 2: Populate UUIDs for existing records
        migrations.RunPython(populate_uuids, reverse_code=migrations.RunPython.noop),
        # Step 3: Alter field to be non-null and unique
        migrations.AlterField(
            model_name='chatmessage',
            name='uuid',
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True),
        ),
    ]
