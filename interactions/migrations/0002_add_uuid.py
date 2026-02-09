# Generated manually on 2026-02-06

from django.db import migrations, models
import uuid


def populate_uuids(apps, schema_editor):
    """Generate unique UUIDs for existing records."""
    Tag = apps.get_model('interactions', 'Tag')
    Mention = apps.get_model('interactions', 'Mention')
    
    for tag in Tag.objects.all():
        tag.uuid = uuid.uuid4()
        tag.save(update_fields=['uuid'])
    
    for mention in Mention.objects.all():
        mention.uuid = uuid.uuid4()
        mention.save(update_fields=['uuid'])


class Migration(migrations.Migration):
    dependencies = [
        ('interactions', '0001_initial'),
    ]

    operations = [
        # Step 1: Add UUID fields with null=True
        migrations.AddField(
            model_name='tag',
            name='uuid',
            field=models.UUIDField(null=True, editable=False, db_index=True),
        ),
        migrations.AddField(
            model_name='mention',
            name='uuid',
            field=models.UUIDField(null=True, editable=False, db_index=True),
        ),
        # Step 2: Populate UUIDs for existing records
        migrations.RunPython(populate_uuids, reverse_code=migrations.RunPython.noop),
        # Step 3: Alter fields to be non-null and unique
        migrations.AlterField(
            model_name='tag',
            name='uuid',
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True),
        ),
        migrations.AlterField(
            model_name='mention',
            name='uuid',
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True),
        ),
    ]
