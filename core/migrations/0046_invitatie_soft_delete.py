# Generated manually — adds soft-delete support to Invitatie

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0045_slug_global_uniqueness'),
    ]

    operations = [
        migrations.AddField(
            model_name='invitatie',
            name='deleted_at',
            field=models.DateTimeField(
                blank=True,
                db_index=True,
                help_text='Data stergerii logice. Null = activ.',
                null=True,
            ),
        ),
    ]
