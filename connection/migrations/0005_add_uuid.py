# Generated manually on 2026-02-06

from django.db import migrations, models
import uuid


def populate_uuids(apps, schema_editor):
    """Generate unique UUIDs for existing records."""
    Follow = apps.get_model('connection', 'Follow')
    Link = apps.get_model('connection', 'Link')
    Message = apps.get_model('connection', 'Message')
    
    for follow in Follow.objects.all():
        follow.uuid = uuid.uuid4()
        follow.save(update_fields=['uuid'])
    
    for link in Link.objects.all():
        link.uuid = uuid.uuid4()
        link.save(update_fields=['uuid'])
    
    for msg in Message.objects.all():
        msg.uuid = uuid.uuid4()
        msg.save(update_fields=['uuid'])


class Migration(migrations.Migration):
    dependencies = [
        ('connection', '0004_follow'),
    ]

    operations = [
        # Step 1: Add UUID fields with null=True
        migrations.AddField(
            model_name='follow',
            name='uuid',
            field=models.UUIDField(null=True, editable=False, db_index=True),
        ),
        migrations.AddField(
            model_name='link',
            name='uuid',
            field=models.UUIDField(null=True, editable=False, db_index=True),
        ),
        migrations.AddField(
            model_name='message',
            name='uuid',
            field=models.UUIDField(null=True, editable=False, db_index=True),
        ),
        # Step 2: Populate UUIDs for existing records
        migrations.RunPython(populate_uuids, reverse_code=migrations.RunPython.noop),
        # Step 3: Alter fields to be non-null and unique
        migrations.AlterField(
            model_name='follow',
            name='uuid',
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True),
        ),
        migrations.AlterField(
            model_name='link',
            name='uuid',
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True),
        ),
        migrations.AlterField(
            model_name='message',
            name='uuid',
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True),
        ),
    ]
