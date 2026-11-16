"""Servicii: checklist-ul de organizare — generat pe luni, din data nunții (exactă sau estimată).

- `genereaza`: la onboarding și din butonul de sugestii; idempotent (nu dublează o sarcină după titlu).
- `recalculeaza`: când se schimbă data (estimată → exactă, sau mutată), termenele sarcinilor GENERATE și
  NEBIFATE se recalculează; cele adăugate manual și cele bifate rămân cum sunt.
- Un termen care ar cădea în trecut (nunta e mai aproape decât sarcina) devine azi: „cât mai curând”.
"""
from datetime import date

from dateutil.relativedelta import relativedelta  # B77: în requirements.txt explicit
from django.db import transaction
from django.db.models import Max

from core.models import ChecklistTask

from .checklist_sarcini import SARCINI


def sarcini() -> list[tuple]:
    """Lista ca (luni, zile, titlu, detalii) — detaliile sunt opționale în `SARCINI`."""
    return [(*s[:3], s[3] if len(s) > 3 else "") for s in SARCINI]


def termen(data_referinta, luni: int, zile: int, azi: date | None = None):
    if data_referinta is None:
        return None
    calculat = data_referinta - relativedelta(months=luni, days=zile)
    azi = azi or date.today()
    if zile >= 0 and calculat < azi:  # sarcinile de dinainte de nuntă nu primesc termen în trecut
        return azi
    return calculat


@transaction.atomic
def genereaza(invitatie, azi: date | None = None) -> list[ChecklistTask]:
    """Creează sarcinile lipsă; întoarce doar ce a creat."""
    existente = set(ChecklistTask.objects.filter(invitation=invitatie).values_list("titlu", flat=True))
    ordine = ChecklistTask.objects.filter(invitation=invitatie).aggregate(m=Max("order"))["m"] or 0
    data = invitatie.data_referinta
    noi = [
        ChecklistTask(invitation=invitatie, titlu=titlu, detalii=detalii, luni_inainte=luni, zile_inainte=zile,
                      deadline=termen(data, luni, zile, azi), order=ordine + i)
        for i, (luni, zile, titlu, detalii) in enumerate(sarcini(), start=1)
        if titlu not in existente
    ]
    return ChecklistTask.objects.bulk_create(noi)


def recalculeaza(invitatie, azi: date | None = None) -> int:
    """Termenele sarcinilor generate și nebifate, după data de referință curentă. Întoarce câte s-au schimbat."""
    data = invitatie.data_referinta
    schimbate = []
    for sarcina in ChecklistTask.objects.filter(invitation=invitatie, completed=False, luni_inainte__isnull=False):
        nou = termen(data, sarcina.luni_inainte, sarcina.zile_inainte, azi)
        if nou != sarcina.deadline:
            sarcina.deadline = nou
            schimbate.append(sarcina)
    ChecklistTask.objects.bulk_update(schimbate, ["deadline"])
    return len(schimbate)
