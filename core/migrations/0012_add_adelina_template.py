from django.db import migrations


TEMPLATE_ALIAS = "adelinaalexandru"
TEMPLATE_URL = "adelina_alexandru.html"


def add_template(apps, schema_editor):
    Templates = apps.get_model("core", "Templates")
    Templates.objects.update_or_create(
        alias=TEMPLATE_ALIAS,
        defaults={
            "titlu": "Adelina & Alexandru",
            "categorie": "nunta",
            "stil": "luxury",
            "descriere": "Invitație elegantă cu accent de aur, secțiuni dedicate familiei și cronometru până la marele eveniment.",
            "template_url": TEMPLATE_URL,
        },
    )


def remove_template(apps, schema_editor):
    Templates = apps.get_model("core", "Templates")
    Templates.objects.filter(alias=TEMPLATE_ALIAS, template_url=TEMPLATE_URL).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0011_raspunsuri_gallery_access_token"),
    ]

    operations = [
        migrations.RunPython(add_template, remove_template),
    ]
