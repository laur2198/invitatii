"""B86, partea 2 din 3: planul de mese aparține invitației, nu userului.

Înainte: un plan per (user, invitație) → mirii, nașii și planner-ul aveau fiecare alt plan.
Acum: un singur plan per invitație. Pentru fiecare invitație rămâne planul owner-ului invitației; dacă el n-are
unul, cel mai recent modificat. Celelalte (copiile colaboratorilor) și planurile fără invitație se șterg.
Nu există date în producție la momentul migrației (2026-11-16). Schema finală: 0063.
"""
from django.db import migrations


def un_plan_pe_invitatie(apps, schema_editor):
    SeatingPlan = apps.get_model("core", "SeatingPlan")
    SeatingPlan.objects.filter(invitatie__isnull=True).delete()
    invitatii = SeatingPlan.objects.values_list("invitatie_id", flat=True).distinct()
    for invitatie_id in list(invitatii):
        planuri = list(SeatingPlan.objects.filter(invitatie_id=invitatie_id).select_related("invitatie")
                       .order_by("-updated_at"))
        pastrat = next((p for p in planuri if p.owner_id == p.invitatie.owner_id), planuri[0])
        SeatingPlan.objects.filter(invitatie_id=invitatie_id).exclude(pk=pastrat.pk).delete()
        SeatingPlan.objects.filter(pk=pastrat.pk).update(actualizat_de_id=pastrat.owner_id)


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0061_plan_mese_campuri_noi"),
    ]

    operations = [
        migrations.RunPython(un_plan_pe_invitatie, migrations.RunPython.noop),
    ]
