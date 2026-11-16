"""
B11: completează client_nume / client_email pe plățile existente, din contul care a plătit,
ca evidența plății să rămână identificabilă și după ce contul e anonimizat.
"""
from django.db import migrations


def completeaza_client(apps, schema_editor):
    Purchase = apps.get_model("core", "Purchase")
    for purchase in Purchase.objects.filter(user__isnull=False).select_related("user"):
        user = purchase.user
        nume = f"{user.first_name} {user.last_name}".strip() or user.username
        Purchase.objects.filter(pk=purchase.pk).update(
            client_nume=purchase.client_nume or nume,
            client_email=purchase.client_email or user.email,
        )


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0050_purchase_client_si_user_set_null"),
    ]

    operations = [
        migrations.RunPython(completeaza_client, migrations.RunPython.noop),
    ]
