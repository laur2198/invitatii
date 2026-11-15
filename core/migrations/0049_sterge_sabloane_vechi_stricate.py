"""
Decizie 2026-11-15: șabloanele de invitație actuale se înlocuiesc în S5. Cele 5 care
erau stricate (B05–B09) se scot acum din catalog:
adelina_alexandru, eden_modern (deja scos de 0048), botez_lumina, majorat_royal, nunta_florala.

Invitațiile care le aveau alese trec pe nunta_minimalist.html (fallback-ul view-ului
public), ca invitații să nu vadă o eroare când fișierele de template sunt șterse.

Revenirea nu readaugă înregistrările: fișierele lor de template sunt șterse din repo,
deci rândurile ar duce din nou la 500.
"""
from django.db import migrations

SCOASE = [
    "adelina_alexandru.html",
    "eden_modern.html",
    "botez_lumina.html",
    "majorat_royal.html",
    "nunta_florala.html",
]
FALLBACK = "nunta_minimalist.html"


def scoate_sabloane(apps, schema_editor):
    Templates = apps.get_model("core", "Templates")
    Invitatie = apps.get_model("core", "Invitatie")
    Invitatie.objects.filter(sablon__in=SCOASE).update(sablon=FALLBACK)
    Templates.objects.filter(template_url__in=SCOASE).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0048_sterge_sablon_eden_modern"),
    ]

    operations = [
        migrations.RunPython(scoate_sabloane, migrations.RunPython.noop),
    ]
