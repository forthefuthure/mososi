# Generated manually to remove social links from Profile model

from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ('accounts', '0012_setup_oauth'),
    ]

    operations = [
        # Remove social links - keep users on our platform
        migrations.RemoveField(
            model_name='profile',
            name='facebook',
        ),
        migrations.RemoveField(
            model_name='profile',
            name='instagram',
        ),
        migrations.RemoveField(
            model_name='profile',
            name='twitter',
        ),
        migrations.RemoveField(
            model_name='profile',
            name='linkedin',
        ),
    ]
