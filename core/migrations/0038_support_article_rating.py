from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0037_dar_digital'),
    ]

    operations = [
        migrations.AddField(
            model_name='supportarticle',
            name='rating_util',
            field=models.PositiveIntegerField(default=0, help_text='Voturi 👍 util'),
        ),
        migrations.AddField(
            model_name='supportarticle',
            name='rating_inutil',
            field=models.PositiveIntegerField(default=0, help_text='Voturi 👎 inutil'),
        ),
    ]
