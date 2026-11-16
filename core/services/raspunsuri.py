"""Servicii: lista de răspunsuri RSVP a organizatorului — adăugare manuală, filtre, statistici, CSV, paginare."""
from datetime import timedelta

from django.core.paginator import InvalidPage, Paginator
from django.db.models import Case, Count, IntegerField, Q, Sum, When
from django.db.models.functions import Coalesce
from django.utils import timezone
from django.utils.timezone import localtime

from core.models import GrupInvitati, Raspunsuri
from core.services import pachete

from . import csv_sigur
from .rsvp import RASPUNSURI_VALIDE, _parse_positive_int

RSVP_PAGE_SIZE = 50
CAMPURI_MANUALE = ("nume", "prenume", "email", "mesaj", "meniu", "alergii")
FILTRE_STATUS = {
    "confirmat": Raspunsuri.RASPUNS_DA,
    "nu_vine": Raspunsuri.RASPUNS_NU,
    "poate": Raspunsuri.RASPUNS_POATE,
}
SORTARI = {"-created_at", "nume", "-numar_persoane"}
CAP_CSV = ["Nume", "Prenume", "Răspuns", "Email", "Persoane", "Meniu", "Alergii", "Mesaj", "Data", "Invitație"]


def adauga_manual(inv, post) -> str | None:
    """Răspuns adăugat de organizator; fără nume și prenume nu se salvează nimic.
    Întoarce mesajul de eroare (B12: peste limita de invitați a pachetului — strictă aici, soft la RSVP) sau None."""
    date = {camp: (post.get(camp) or "").strip() for camp in CAMPURI_MANUALE}
    if not (date["nume"] and date["prenume"]):
        return None
    raspuns = (post.get("raspuns") or "da").strip().lower()
    if raspuns not in RASPUNSURI_VALIDE:
        raspuns = Raspunsuri.RASPUNS_DA
    numar = _parse_positive_int((post.get("numar_persoane") or "").strip(), default=1)
    confirmare = raspuns == Raspunsuri.RASPUNS_DA
    if confirmare and pachete.peste_limita_invitati(inv, in_plus=numar):
        limita = pachete.drepturi(inv).max_invitati
        return f"Pachetul invitației include {limita} de invitați confirmați. Alegeți un pachet superior."
    Raspunsuri.objects.create(invitatie=inv, confirmare=confirmare, raspuns=raspuns, numar_persoane=numar, **date)
    return None


def _cautare(qs, text):
    return qs.filter(
        Q(nume__icontains=text) | Q(prenume__icontains=text) | Q(mesaj__icontains=text)
        | Q(invitatie__prenume_mireasa__icontains=text) | Q(invitatie__prenume_mire__icontains=text)
    )


def raspunsuri_filtrate(curenta, id_accesibile, get):
    """Răspunsurile invitației selectate (sau ale tuturor accesibile), cu ?q, ?status, ?grup, ?sort."""
    baza = {"invitatie": curenta} if curenta else {"invitatie_id__in": id_accesibile}
    qs = Raspunsuri.objects.filter(**baza).select_related("invitatie").prefetch_related("grupuri")
    text = (get.get("q") or "").strip()
    if text:
        qs = _cautare(qs, text)
    status = FILTRE_STATUS.get((get.get("status") or "").strip())
    if status:
        qs = qs.filter(raspuns=status)
    grup_id = (get.get("grup") or "").strip()
    if grup_id.isdigit():  # B62: ?grup=abc dădea 500
        qs = qs.filter(grupuri__pk=grup_id)
    sortare = (get.get("sort") or "").strip()
    return qs.order_by(sortare if sortare in SORTARI else "-created_at")


def _persoane(raspuns):
    return Coalesce(Sum(Case(When(raspuns=raspuns, then="numar_persoane"), default=0,
                             output_field=IntegerField())), 0)


def _numar(raspuns):
    return Count(Case(When(raspuns=raspuns, then=1), output_field=IntegerField()))


def _procent(parte, total):
    return round(parte * 100 / total) if total else 0


def statistici(qs) -> dict:
    agg = qs.aggregate(
        confirmed_people=_persoane(Raspunsuri.RASPUNS_DA),
        declined_people=_persoane(Raspunsuri.RASPUNS_NU),
        poate_people=_persoane(Raspunsuri.RASPUNS_POATE),
        declined_count=_numar(Raspunsuri.RASPUNS_NU),
        poate_count=_numar(Raspunsuri.RASPUNS_POATE),
    )
    total = agg["confirmed_people"] + agg["declined_people"] + agg["poate_people"]
    return {
        **agg,
        "total_persons": total,
        "confirmed_pct": _procent(agg["confirmed_people"], total),
        "declined_pct": _procent(agg["declined_people"], total),
    }


def scrie_csv(qs, fisier) -> None:
    writer = csv_sigur.writer(fisier)  # B64: fără injecție de formule
    writer.writerow(CAP_CSV)
    meniuri, raspunsuri = dict(Raspunsuri.MENIU_CHOICES), dict(Raspunsuri.RASPUNS_CHOICES)
    for r in qs:
        writer.writerow([
            r.nume, r.prenume, raspunsuri.get(r.raspuns, r.raspuns.upper()), r.email, r.numar_persoane,
            meniuri.get(r.meniu, r.meniu), r.alergii, r.mesaj,
            localtime(r.created_at).strftime("%d.%m.%Y %H:%M"), str(r.invitatie),
        ])


def _pagina(qs, numar):
    paginator = Paginator(qs, RSVP_PAGE_SIZE)
    try:
        return paginator, paginator.page(numar or 1)
    except InvalidPage:  # pagină inexistentă sau care nu e număr
        return paginator, paginator.page(1)


def context_lista(curenta, invitatii, qs, numar_pagina) -> dict:
    id_accesibile = invitatii.values_list("id", flat=True)
    acum = timezone.now()
    paginator, pagina = _pagina(qs, numar_pagina)
    return {
        "invitatii": invitatii,
        "current_invitation": curenta,
        "raspunsuri": pagina,
        "page_obj": pagina,
        "is_paginated": paginator.num_pages > 1,
        **statistici(qs),
        "prezenti_count": Raspunsuri.objects.filter(invitatie_id__in=id_accesibile, is_present=True).count(),
        "last7": Raspunsuri.objects.filter(invitatie_id__in=id_accesibile,
                                           created_at__gte=acum - timedelta(days=7)).count(),
        "now_str": localtime(acum).strftime("%d.%m.%Y %H:%M"),
        "sidebar_active": "raspunsurile_mele",
        "meniu_choices": Raspunsuri.MENIU_CHOICES,
        "raspuns_choices": Raspunsuri.RASPUNS_CHOICES,
        "grupuri_all": GrupInvitati.objects.filter(invitatie_id__in=id_accesibile).select_related("invitatie"),
    }
