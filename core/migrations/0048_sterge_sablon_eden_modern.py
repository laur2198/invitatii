"""
B09: migrația 0014 a înregistrat șablonul „Eden Modern” (eden_modern.html), dar fișierul
n-a existat niciodată în repo → orice afișare dădea 500 (TemplateDoesNotExist).

- șterge înregistrarea din Templates (dispare din catalog);
- invitațiile care îl aveau deja ales trec pe nunta_minimalist.html — același fallback
  pe care îl folosește view-ul public când `sablon` e gol — ca invitații să vadă
  invitația în loc de o eroare.
"""
from django.db import migrations

ALIAS = "eden_modern"
FISIER_LIPSA = "eden_modern.html"
FALLBACK = "nunta_minimalist.html"


def sterge_sablon(apps, schema_editor):
    Templates = apps.get_model("core", "Templates")
    Invitatie = apps.get_model("core", "Invitatie")
    Invitatie.objects.filter(sablon=FISIER_LIPSA).update(sablon=FALLBACK)
    Templates.objects.filter(alias=ALIAS, template_url=FISIER_LIPSA).delete()


def readauga_sablon(apps, schema_editor):
    """Revenire: doar înregistrarea din catalog (alegerea invitațiilor nu se poate reface)."""
    Templates = apps.get_model("core", "Templates")
    Templates.objects.update_or_create(
        alias=ALIAS,
        defaults={
            "titlu": "Eden Modern",
            "categorie": "nunta",
            "stil": "modern",
            "descriere": (
                "Invitatie moderna cu accent verde-salvie si detalii aurii, include "
                "timeline, galerii familiare si RSVP animat."
            ),
            "template_url": FISIER_LIPSA,
        },
    )


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0047_notificare_composite_index"),
    ]

    operations = [
        migrations.RunPython(sterge_sablon, readauga_sablon),
    ]
