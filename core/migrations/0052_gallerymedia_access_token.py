import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    """B61: fișierul din galerie reține tokenul invitatului care l-a încărcat."""

    dependencies = [
        ('core', '0051_purchase_completeaza_client'),
    ]

    operations = [
        migrations.AddField(
            model_name='gallerymedia',
            name='access_token',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                                    related_name='media', to='core.galleryaccesstoken'),
        ),
    ]
