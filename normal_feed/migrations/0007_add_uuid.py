# Generated manually on 2026-02-06

from django.db import migrations, models
import uuid


def populate_uuids(apps, schema_editor):
    """Generate unique UUIDs for existing records."""
    NormalPost = apps.get_model('normal_feed', 'NormalPost')
    Reaction = apps.get_model('normal_feed', 'Reaction')
    Comment = apps.get_model('normal_feed', 'Comment')
    
    for post in NormalPost.objects.all():
        post.uuid = uuid.uuid4()
        post.save(update_fields=['uuid'])
    
    for reaction in Reaction.objects.all():
        reaction.uuid = uuid.uuid4()
        reaction.save(update_fields=['uuid'])
    
    for comment in Comment.objects.all():
        comment.uuid = uuid.uuid4()
        comment.save(update_fields=['uuid'])


class Migration(migrations.Migration):
    dependencies = [
        ('normal_feed', '0006_normalpost_visibility'),
    ]

    operations = [
        # Step 1: Add UUID fields with null=True
        migrations.AddField(
            model_name='normalpost',
            name='uuid',
            field=models.UUIDField(null=True, editable=False, db_index=True),
        ),
        migrations.AddField(
            model_name='reaction',
            name='uuid',
            field=models.UUIDField(null=True, editable=False, db_index=True),
        ),
        migrations.AddField(
            model_name='comment',
            name='uuid',
            field=models.UUIDField(null=True, editable=False, db_index=True),
        ),
        # Step 2: Populate UUIDs for existing records
        migrations.RunPython(populate_uuids, reverse_code=migrations.RunPython.noop),
        # Step 3: Alter fields to be non-null and unique
        migrations.AlterField(
            model_name='normalpost',
            name='uuid',
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True),
        ),
        migrations.AlterField(
            model_name='reaction',
            name='uuid',
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True),
        ),
        migrations.AlterField(
            model_name='comment',
            name='uuid',
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True),
        ),
    ]
