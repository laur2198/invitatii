from django.db import migrations


TEMPLATE_ALIAS = "eden_modern"
TEMPLATE_URL = "eden_modern.html"


def add_template(apps, schema_editor):
    Templates = apps.get_model("core", "Templates")
    Templates.objects.update_or_create(
        alias=TEMPLATE_ALIAS,
        defaults={
            "titlu": "Eden Modern",
            "categorie": "nunta",
            "stil": "modern",
            "descriere": (
                "Invitatie moderna cu accent verde-salvie si detalii aurii, include timeline, galerii familiare si RSVP animat."
            ),
            "template_url": TEMPLATE_URL,
        },
    )


def remove_template(apps, schema_editor):
    Templates = apps.get_model("core", "Templates")
    Templates.objects.filter(alias=TEMPLATE_ALIAS, template_url=TEMPLATE_URL).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0013_add_belvedere_template"),
    ]

    operations = [
        migrations.RunPython(add_template, remove_template),
    ]
