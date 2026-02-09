# Generated manually on 2026-02-06

from django.db import migrations, models
import uuid


def populate_uuids(apps, schema_editor):
    """Generate unique UUIDs for existing records."""
    CompanyProfile = apps.get_model('business_feed', 'CompanyProfile')
    BusinessPost = apps.get_model('business_feed', 'BusinessPost')
    BusinessApplication = apps.get_model('business_feed', 'BusinessApplication')
    SavedSearch = apps.get_model('business_feed', 'SavedSearch')
    
    for company in CompanyProfile.objects.all():
        company.uuid = uuid.uuid4()
        company.save(update_fields=['uuid'])
    
    for post in BusinessPost.objects.all():
        post.uuid = uuid.uuid4()
        post.save(update_fields=['uuid'])
    
    for app in BusinessApplication.objects.all():
        app.uuid = uuid.uuid4()
        app.save(update_fields=['uuid'])
    
    for search in SavedSearch.objects.all():
        search.uuid = uuid.uuid4()
        search.save(update_fields=['uuid'])


class Migration(migrations.Migration):
    dependencies = [
        ('business_feed', '0003_savedsearch_alter_businesspost_options_and_more'),
    ]

    operations = [
        # Step 1: Add UUID fields with null=True
        migrations.AddField(
            model_name='companyprofile',
            name='uuid',
            field=models.UUIDField(null=True, editable=False, db_index=True),
        ),
        migrations.AddField(
            model_name='businesspost',
            name='uuid',
            field=models.UUIDField(null=True, editable=False, db_index=True),
        ),
        migrations.AddField(
            model_name='businessapplication',
            name='uuid',
            field=models.UUIDField(null=True, editable=False, db_index=True),
        ),
        migrations.AddField(
            model_name='savedsearch',
            name='uuid',
            field=models.UUIDField(null=True, editable=False, db_index=True),
        ),
        # Step 2: Populate UUIDs for existing records
        migrations.RunPython(populate_uuids, reverse_code=migrations.RunPython.noop),
        # Step 3: Alter fields to be non-null and unique
        migrations.AlterField(
            model_name='companyprofile',
            name='uuid',
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True),
        ),
        migrations.AlterField(
            model_name='businesspost',
            name='uuid',
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True),
        ),
        migrations.AlterField(
            model_name='businessapplication',
            name='uuid',
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True),
        ),
        migrations.AlterField(
            model_name='savedsearch',
            name='uuid',
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True),
        ),
    ]
