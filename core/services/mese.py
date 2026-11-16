"""Servicii: planul de mese (sumarul ocupării)."""

# ---------------------------------------------------------------------------
# Seating helpers
# ---------------------------------------------------------------------------

def _compute_seating_summary(plan_data):
    plan_data = plan_data or {}
    tables = plan_data.get("tables") or []
    unassigned = plan_data.get("unassigned") or []
    total_capacity = sum(max(0, int(table.get("capacity") or 0)) for table in tables)
    assigned = sum(
        max(0, int(guest.get("count") or 0))
        for table in tables
        for guest in table.get("guests", [])
    )
    total_confirmed = assigned + sum(max(0, int(guest.get("count") or 0)) for guest in unassigned)
    effective_capacity = max(total_capacity, total_confirmed)
    free = max(effective_capacity - assigned, 0)
    return {
        "tables": len(tables),
        "total_capacity": effective_capacity,
        "occupied": assigned,
        "free": free,
        "confirmed": total_confirmed,
    }


# ---------------------------------------------------------------------------
# B86: un plan per invitație, comun mirilor și colaboratorilor
# ---------------------------------------------------------------------------

PLAN_GOL = {"tables": [], "unassigned": []}
PERMISIUNE_EDITARE = "manage_guests"  # mirii, co-organizatorul, organizatorul, nașii, planner-ul


class ConflictVersiune(Exception):
    """Planul a fost salvat între timp de altcineva (versiunea trimisă e mai veche)."""


def plan_pentru(invitatie):
    from core.models import SeatingPlan
    return SeatingPlan.objects.get_or_create(invitatie=invitatie, defaults={"data": dict(PLAN_GOL)})


def poate_edita(user, invitatie) -> bool:
    from core.services.acces import user_has_perm
    return user_has_perm(user, invitatie, PERMISIUNE_EDITARE)


def invitat_in_plan(raspuns) -> dict:
    """Forma unui invitat confirmat în plan (numele și numărul vin mereu din RSVP, nu din plan)."""
    return {
        "id": str(raspuns.id),
        "name": " ".join(filter(None, [raspuns.nume, raspuns.prenume])) or "Invitat",
        "group": raspuns.invitatie.oras or "Invitați confirmați",
        "count": max(1, raspuns.numar_persoane or 1),
    }


def invitati_confirmati(invitatie) -> list[dict]:
    from core.models import Raspunsuri
    qs = (Raspunsuri.objects.filter(invitatie=invitatie, confirmare=True).select_related("invitatie")
          .order_by("nume", "prenume"))
    return [invitat_in_plan(r) for r in qs]


def _curata_lista(oaspeti, din_rsvp, vazuti) -> tuple[list, bool]:
    """Păstrează doar invitații încă confirmați, cu datele la zi din RSVP; fără dubluri."""
    noi, schimbat = [], False
    for oaspete in oaspeti:
        cheie = str(oaspete.get("id"))
        info = din_rsvp.get(cheie)
        if not info or cheie in vazuti:
            schimbat = True
            continue
        schimbat = schimbat or oaspete != info
        noi.append(info)
        vazuti.add(cheie)
    return noi, schimbat


def sincronizeaza(plan, confirmati: list[dict]) -> dict:
    """Aduce planul la zi cu RSVP-urile: scoate ce nu mai e confirmat, adaugă noii confirmați la „nealocați”."""
    data = plan.data or dict(PLAN_GOL)
    data.setdefault("tables", [])
    data.setdefault("unassigned", [])
    din_rsvp = {o["id"]: o for o in confirmati}
    vazuti, schimbat = set(), False
    for masa in data["tables"]:
        masa["guests"], s = _curata_lista(masa.get("guests", []), din_rsvp, vazuti)
        schimbat = schimbat or s
    data["unassigned"], s = _curata_lista(data["unassigned"], din_rsvp, vazuti)
    schimbat = schimbat or s
    for oaspete in confirmati:
        if oaspete["id"] not in vazuti:
            data["unassigned"].append(oaspete)
            schimbat = True
    if schimbat:
        plan.data = data
        plan.save(update_fields=["data", "updated_at"])
    return data


def salveaza(plan, data: dict, user, versiune) -> None:
    """Salvare cu verificarea versiunii (atomic). `versiune` = cea pe care a încărcat-o cel care salvează."""
    from django.db.models import F
    from django.utils import timezone

    from core.models import SeatingPlan
    data.setdefault("tables", [])
    data.setdefault("unassigned", [])
    actualizate = SeatingPlan.objects.filter(pk=plan.pk, versiune=versiune).update(
        data=data, actualizat_de=user, versiune=F("versiune") + 1, updated_at=timezone.now(),
    )
    if not actualizate:
        raise ConflictVersiune
    plan.refresh_from_db()
