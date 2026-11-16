"""B86, partea 3 din 3: schema finală — un plan per invitație (OneToOne), fără `owner`.

Separată de 0062 (datele) pentru că PostgreSQL nu face ALTER TABLE în aceeași tranzacție cu ștergeri de rânduri.
"""
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0062_plan_mese_un_plan_pe_invitatie"),
    ]

    operations = [
        migrations.AlterUniqueTogether(name="seatingplan", unique_together=set()),
        migrations.RemoveField(model_name="seatingplan", name="owner"),
        migrations.AlterField(
            model_name="seatingplan",
            name="invitatie",
            field=models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="plan_mese",
                                       to="core.invitatie"),
        ),
    ]
