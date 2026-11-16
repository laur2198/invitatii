"""B86, partea 1 din 3: câmpurile noi ale planului de mese (`actualizat_de`, `versiune`).

Separat de mutarea datelor (0062): pe PostgreSQL, Django amână CREATE INDEX pentru cheia străină nouă până la
finalul migrației, iar un index creat după modificări de rânduri în aceeași tranzacție e refuzat.
"""
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("core", "0060_plan_fara_limita_invitati"),
    ]

    operations = [
        migrations.AddField(
            model_name="seatingplan",
            name="actualizat_de",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                                    related_name="planuri_mese_actualizate", to=settings.AUTH_USER_MODEL),
        ),
        migrations.AddField(
            model_name="seatingplan",
            name="versiune",
            field=models.PositiveIntegerField(default=1),
        ),
    ]
