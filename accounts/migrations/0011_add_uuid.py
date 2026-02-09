# Generated manually on 2026-02-06

from django.db import migrations, models
import uuid


def populate_uuid(apps, schema_editor):
    """Generate unique UUIDs for existing records."""
    Profile = apps.get_model('accounts', 'Profile')
    for profile in Profile.objects.all():
        profile.uuid = uuid.uuid4()
        profile.save(update_fields=['uuid'])


class Migration(migrations.Migration):
    dependencies = [
        ('accounts', '0010_add_phone_fields'),
    ]

    operations = [
        # Step 1: Add UUID field with null=True
        migrations.AddField(
            model_name='profile',
            name='uuid',
            field=models.UUIDField(null=True, editable=False, db_index=True),
        ),
        # Step 2: Populate UUIDs for existing records
        migrations.RunPython(populate_uuid, reverse_code=migrations.RunPython.noop),
        # Step 3: Alter field to be non-null and unique
        migrations.AlterField(
            model_name='profile',
            name='uuid',
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True),
        ),
    ]
