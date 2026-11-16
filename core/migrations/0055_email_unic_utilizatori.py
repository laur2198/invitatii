"""B18: login-ul se face doar cu emailul → emailul trebuie să fie unic (fără diferențe de majuscule).

Index unic pe LOWER(email), doar pentru emailurile nevide (conturile anonimizate și cele Facebook fără
email au emailul gol). Același SQL merge pe PostgreSQL și pe SQLite (indexuri parțiale pe expresii).
Formularele verificau deja unicitatea; indexul închide și cursele dintre două cereri simultane.
"""
from django.db import migrations
from django.db.models.functions import Lower

SQL_CREARE = (
    "CREATE UNIQUE INDEX core_user_email_unic ON auth_user (LOWER(email)) WHERE email <> ''"
)
SQL_STERGERE = "DROP INDEX core_user_email_unic"


def verifica_duplicate(apps, schema_editor):
    """Oprește migrația cu un mesaj clar dacă există deja emailuri duplicate (altfel: eroare SQL opacă)."""
    from django.db.models import Count

    User = apps.get_model("auth", "User")
    duplicate = (
        User.objects.exclude(email="")
        .annotate(email_mic=Lower("email"))
        .values("email_mic")
        .annotate(n=Count("id"))
        .filter(n__gt=1)
    )
    if duplicate.exists():
        raise RuntimeError(
            f"{duplicate.count()} adrese de email sunt folosite de mai multe conturi. "
            "Rezolvă-le manual (unește sau schimbă emailul) înainte de această migrație."
        )


class Migration(migrations.Migration):
    dependencies = [
        ("auth", "0012_alter_user_first_name_max_length"),
        ("core", "0054_profil_termeni_acceptati"),
    ]

    operations = [
        migrations.RunPython(verifica_duplicate, migrations.RunPython.noop),
        migrations.RunSQL(SQL_CREARE, SQL_STERGERE),
    ]
