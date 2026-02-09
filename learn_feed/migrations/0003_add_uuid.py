# Generated manually on 2026-02-06

from django.db import migrations, models
import uuid


def populate_uuids(apps, schema_editor):
    """Generate unique UUIDs for existing records."""
    KnowledgePost = apps.get_model('learn_feed', 'KnowledgePost')
    Answer = apps.get_model('learn_feed', 'Answer')
    
    for post in KnowledgePost.objects.all():
        post.uuid = uuid.uuid4()
        post.save(update_fields=['uuid'])
    
    for answer in Answer.objects.all():
        answer.uuid = uuid.uuid4()
        answer.save(update_fields=['uuid'])


class Migration(migrations.Migration):
    dependencies = [
        ('learn_feed', '0002_remove_knowledgepost_upvotes_and_more'),
    ]

    operations = [
        # Step 1: Add UUID fields with null=True
        migrations.AddField(
            model_name='knowledgepost',
            name='uuid',
            field=models.UUIDField(null=True, editable=False, db_index=True),
        ),
        migrations.AddField(
            model_name='answer',
            name='uuid',
            field=models.UUIDField(null=True, editable=False, db_index=True),
        ),
        # Step 2: Populate UUIDs for existing records
        migrations.RunPython(populate_uuids, reverse_code=migrations.RunPython.noop),
        # Step 3: Alter fields to be non-null and unique
        migrations.AlterField(
            model_name='knowledgepost',
            name='uuid',
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True),
        ),
        migrations.AlterField(
            model_name='answer',
            name='uuid',
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True),
        ),
    ]
