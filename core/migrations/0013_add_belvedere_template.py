from django.db import migrations


TEMPLATE_ALIAS = "belvedere_nocturn"
TEMPLATE_URL = "belvedere_nocturn.html"


def add_template(apps, schema_editor):
    Templates = apps.get_model("core", "Templates")
    Templates.objects.update_or_create(
        alias=TEMPLATE_ALIAS,
        defaults={
            "titlu": "Belvedere Nocturn",
            "categorie": "nunta",
            "stil": "luxury",
            "descriere": (
                "Invitatie de seara in tonuri de verde inchis si auriu, cu sectiuni dedicate"
                " familiei, cronologie eleganta si formular RSVP integrat."
            ),
            "template_url": TEMPLATE_URL,
        },
    )


def remove_template(apps, schema_editor):
    Templates = apps.get_model("core", "Templates")
    Templates.objects.filter(alias=TEMPLATE_ALIAS, template_url=TEMPLATE_URL).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0012_add_adelina_template"),
    ]

    operations = [
        migrations.RunPython(add_template, remove_template),
    ]
