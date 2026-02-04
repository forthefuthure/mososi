# Generated migration for phone fields

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0008_privacypolicy_termsofservice'),
    ]

    operations = [
        migrations.AddField(
            model_name='profile',
            name='country_code',
            field=models.CharField(blank=True, help_text='Country calling code (e.g., +1, +44, +91)', max_length=5, null=True),
        ),
        migrations.AddField(
            model_name='profile',
            name='phone_number',
            field=models.CharField(blank=True, help_text='Phone number without country code (7-15 digits)', max_length=15, null=True),
        ),
        migrations.AlterField(
            model_name='profile',
            name='phone',
            field=models.CharField(blank=True, help_text='Full phone number with country code (e.g., +1234567890)', max_length=20, null=True, unique=True),
        ),
        migrations.AddField(
            model_name='profile',
            name='phone_verified',
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name='profile',
            name='phone_verified_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='profile',
            name='allow_contact_discovery',
            field=models.BooleanField(default=True, help_text='Allow others to find you via phone number'),
        ),
        migrations.AddConstraint(
            model_name='profile',
            constraint=models.UniqueConstraint(
                condition=models.Q(phone_number__isnull=False),
                fields=['country_code', 'phone_number'],
                name='unique_phone_globally'
            ),
        ),
    ]
