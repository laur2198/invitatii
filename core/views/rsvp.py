"""
RSVP response views.
"""
import csv
from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.db.models import Case, Count, IntegerField, Q, Sum, When
from django.db.models.functions import Coalesce
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.timezone import localtime

from core.models import Invitatie, Raspunsuri

from ._base import (
    _get_accessible_events,
    _parse_confirmare,
    _parse_positive_int,
    user_can_access_event,
)


from uuid import UUID as _UUID

from django.views.decorators.http import require_POST as _require_POST

from ._base import _process_rsvp_submission


@_require_POST
def rsvp_confirmare(request, slug_or_id: str):
    """
    Dedicated RSVP confirmation endpoint.
    Referenced in urls.py but was not implemented in the original views.py.
    Delegates to the shared RSVP submission helper used by invitatie_publica_by_slug.
    """
    inv = Invitatie.objects.filter(link_personalizat=slug_or_id).first()
    if not inv:
        try:
            _ = _UUID(slug_or_id)
            inv = get_object_or_404(Invitatie, id=slug_or_id)
        except ValueError:
            inv = None

    if not inv:
        raise Http404("Invitatia nu a fost gasita.")

    redirect_response = _process_rsvp_submission(
        request,
        inv,
        "inv_publica",
        {"slug_or_id": slug_or_id},
    )
    if redirect_response:
        return redirect_response
    return redirect("inv_publica", slug_or_id=slug_or_id)


@login_required
def raspunsurile_mele(request):
    """Review RSVP responses, allow manual additions, and export CSV."""
    if request.method == "POST":
        invitatie_id = request.POST.get("invitatie_id")
        inv = get_object_or_404(Invitatie, id=invitatie_id)
        if not user_can_access_event(request.user, inv):
            raise Http404("Invitatia nu a fost gasita.")

        confirmare = _parse_confirmare(request.POST.get("confirmare"), default=True)
        nume = (request.POST.get("nume") or "").strip()
        prenume = (request.POST.get("prenume") or "").strip()
        nr_raw = (request.POST.get("numar_persoane") or "").strip()
        mesaj = (request.POST.get("mesaj") or "").strip()

        numar_persoane = _parse_positive_int(nr_raw, default=1)

        if nume and prenume:
            Raspunsuri.objects.create(
                invitatie=inv,
                confirmare=confirmare,
                nume=nume,
                prenume=prenume,
                numar_persoane=numar_persoane,
                mesaj=mesaj,
            )
        return redirect("raspunsurile_mele")

    invitatii = _get_accessible_events(request.user).order_by("-created_at")
    accessible_inv_ids = invitatii.values_list("id", flat=True)
    qs = (
        Raspunsuri.objects.filter(invitatie_id__in=accessible_inv_ids)
        .select_related("invitatie")
        .order_by("-created_at")
    )

    q = (request.GET.get("q") or "").strip()
    if q:
        qs = qs.filter(
            Q(nume__icontains=q)
            | Q(prenume__icontains=q)
            | Q(mesaj__icontains=q)
            | Q(invitatie__prenume_mireasa__icontains=q)
            | Q(invitatie__prenume_mire__icontains=q)
        )

    status = (request.GET.get("status") or "").strip()
    if status == "confirmat":
        qs = qs.filter(confirmare=True)
    elif status == "nu_vine":
        qs = qs.filter(confirmare=False)

    inv_id = (request.GET.get("inv") or "").strip()
    if inv_id:
        qs = qs.filter(invitatie_id=inv_id)

    sort = (request.GET.get("sort") or "").strip() or "-created_at"
    if sort not in {"-created_at", "nume", "-numar_persoane"}:
        sort = "-created_at"
    qs = qs.order_by(sort)

    agg = qs.aggregate(
        confirmed_people=Coalesce(
            Sum(
                Case(
                    When(confirmare=True, then="numar_persoane"),
                    default=0,
                    output_field=IntegerField(),
                )
            ),
            0,
        ),
        declined_people=Coalesce(
            Sum(
                Case(
                    When(confirmare=False, then="numar_persoane"),
                    default=0,
                    output_field=IntegerField(),
                )
            ),
            0,
        ),
        declined_count=Count(
            Case(When(confirmare=False, then=1), output_field=IntegerField())
        ),
    )
    confirmed_people = agg["confirmed_people"]
    declined_people = agg["declined_people"]
    declined_count = agg["declined_count"]
    total_persons = confirmed_people + declined_people
    confirmed_pct = round(confirmed_people * 100 / total_persons) if total_persons else 0
    declined_pct = round(declined_people * 100 / total_persons) if total_persons else 0

    now = timezone.now()
    last7 = Raspunsuri.objects.filter(
        invitatie_id__in=accessible_inv_ids,
        created_at__gte=now - timedelta(days=7),
    ).count()

    if (request.GET.get("export") or "").lower() == "csv":
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="raspunsuri.csv"'
        writer = csv.writer(response)
        writer.writerow(
            ["Nume", "Prenume", "Confirmare", "Persoane", "Mesaj", "Data", "Invitație"]
        )
        for r in qs:
            writer.writerow(
                [
                    r.nume,
                    r.prenume,
                    "DA" if r.confirmare else "NU",
                    r.numar_persoane,
                    r.mesaj,
                    localtime(r.created_at).strftime("%d.%m.%Y %H:%M"),
                    str(r.invitatie),
                ]
            )
        return response

    context = {
        "invitatii": invitatii,
        "raspunsuri": qs,
        "total_persons": total_persons,
        "confirmed_people": confirmed_people,
        "confirmed_pct": confirmed_pct,
        "declined_people": declined_people,
        "declined_count": declined_count,
        "declined_pct": declined_pct,
        "last7": last7,
        "now_str": localtime(now).strftime("%d.%m.%Y %H:%M"),
        "sidebar_active": "raspunsurile_mele",
    }
    return render(request, "raspunsurile_mele.html", context)
