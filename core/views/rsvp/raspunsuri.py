"""Lista de răspunsuri a organizatorului (filtre, paginare, export)."""
from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.core.paginator import InvalidPage, Paginator
from django.db.models import Case, Count, IntegerField, Q, Sum, When
from django.db.models.functions import Coalesce
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.timezone import localtime

from core.models import GrupInvitati, Invitatie, Raspunsuri
from core.services import csv_sigur
from core.services.acces import _get_selected_event, user_can_access_event
from core.services.parametri import uuid_valid
from core.services.rsvp import _parse_positive_int

RSVP_PAGE_SIZE = 50


@login_required
def raspunsurile_mele(request):
    """Review RSVP responses, allow manual additions, and export CSV."""
    if request.method == "POST":
        invitatie_id = uuid_valid(request.POST.get("invitatie_id"))  # B62: id invalid → 404, nu 500
        if not invitatie_id:
            raise Http404("Invitatia nu a fost gasita.")
        inv = get_object_or_404(Invitatie, id=invitatie_id)
        if not user_can_access_event(request.user, inv):
            raise Http404("Invitatia nu a fost gasita.")

        raspuns_raw = (request.POST.get("raspuns") or "da").strip().lower()
        valid = {Raspunsuri.RASPUNS_DA, Raspunsuri.RASPUNS_NU, Raspunsuri.RASPUNS_POATE}
        if raspuns_raw not in valid:
            raspuns_raw = Raspunsuri.RASPUNS_DA
        confirmare = raspuns_raw == Raspunsuri.RASPUNS_DA

        nume = (request.POST.get("nume") or "").strip()
        prenume = (request.POST.get("prenume") or "").strip()
        email = (request.POST.get("email") or "").strip()
        nr_raw = (request.POST.get("numar_persoane") or "").strip()
        mesaj = (request.POST.get("mesaj") or "").strip()
        meniu = (request.POST.get("meniu") or "").strip()
        alergii = (request.POST.get("alergii") or "").strip()

        numar_persoane = _parse_positive_int(nr_raw, default=1)

        if nume and prenume:
            Raspunsuri.objects.create(
                invitatie=inv,
                confirmare=confirmare,
                raspuns=raspuns_raw,
                nume=nume,
                prenume=prenume,
                email=email,
                numar_persoane=numar_persoane,
                meniu=meniu,
                alergii=alergii,
                mesaj=mesaj,
            )
        return redirect("raspunsurile_mele")

    # _get_selected_event citeste ?inv= > sesiune > prima invitatie
    current_invitation, invitatii, _ = _get_selected_event(request)
    invitatii = invitatii.order_by("-created_at")
    accessible_inv_ids = invitatii.values_list("id", flat=True)

    # Filtram implicit dupa invitatia selectata; daca nu exista, aratam toate
    base_filter = {"invitatie": current_invitation} if current_invitation else {"invitatie_id__in": accessible_inv_ids}

    qs = (
        Raspunsuri.objects.filter(**base_filter)
        .select_related("invitatie")
        .prefetch_related("grupuri")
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
        qs = qs.filter(raspuns=Raspunsuri.RASPUNS_DA)
    elif status == "nu_vine":
        qs = qs.filter(raspuns=Raspunsuri.RASPUNS_NU)
    elif status == "poate":
        qs = qs.filter(raspuns=Raspunsuri.RASPUNS_POATE)

    grup_id = (request.GET.get("grup") or "").strip()
    if grup_id.isdigit():  # B62: ?grup=abc dădea 500
        qs = qs.filter(grupuri__pk=grup_id)

    sort = (request.GET.get("sort") or "").strip() or "-created_at"
    if sort not in {"-created_at", "nume", "-numar_persoane"}:
        sort = "-created_at"
    qs = qs.order_by(sort)

    agg = qs.aggregate(
        confirmed_people=Coalesce(
            Sum(
                Case(
                    When(raspuns=Raspunsuri.RASPUNS_DA, then="numar_persoane"),
                    default=0,
                    output_field=IntegerField(),
                )
            ),
            0,
        ),
        declined_people=Coalesce(
            Sum(
                Case(
                    When(raspuns=Raspunsuri.RASPUNS_NU, then="numar_persoane"),
                    default=0,
                    output_field=IntegerField(),
                )
            ),
            0,
        ),
        poate_people=Coalesce(
            Sum(
                Case(
                    When(raspuns=Raspunsuri.RASPUNS_POATE, then="numar_persoane"),
                    default=0,
                    output_field=IntegerField(),
                )
            ),
            0,
        ),
        declined_count=Count(
            Case(When(raspuns=Raspunsuri.RASPUNS_NU, then=1), output_field=IntegerField())
        ),
        poate_count=Count(
            Case(When(raspuns=Raspunsuri.RASPUNS_POATE, then=1), output_field=IntegerField())
        ),
    )
    confirmed_people = agg["confirmed_people"]
    declined_people = agg["declined_people"]
    poate_people = agg["poate_people"]
    declined_count = agg["declined_count"]
    poate_count = agg["poate_count"]
    total_persons = confirmed_people + declined_people + poate_people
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
        writer = csv_sigur.writer(response)  # B64
        writer.writerow(
            ["Nume", "Prenume", "Răspuns", "Email", "Persoane", "Meniu", "Alergii", "Mesaj", "Data", "Invitație"]
        )
        meniu_labels = dict(Raspunsuri.MENIU_CHOICES)
        raspuns_labels = dict(Raspunsuri.RASPUNS_CHOICES)
        for r in qs:
            writer.writerow(
                [
                    r.nume,
                    r.prenume,
                    raspuns_labels.get(r.raspuns, r.raspuns.upper()),
                    r.email,
                    r.numar_persoane,
                    meniu_labels.get(r.meniu, r.meniu),
                    r.alergii,
                    r.mesaj,
                    localtime(r.created_at).strftime("%d.%m.%Y %H:%M"),
                    str(r.invitatie),
                ]
            )
        return response

    prezenti_count = (
        Raspunsuri.objects.filter(invitatie_id__in=accessible_inv_ids, is_present=True).count()
    )
    grupuri_all = GrupInvitati.objects.filter(invitatie_id__in=accessible_inv_ids).select_related("invitatie")

    paginator = Paginator(qs, RSVP_PAGE_SIZE)
    page_number = request.GET.get("page") or 1
    try:
        page_obj = paginator.page(page_number)
    except InvalidPage:  # pagină inexistentă sau care nu e număr
        page_obj = paginator.page(1)

    context = {
        "invitatii": invitatii,
        "current_invitation": current_invitation,
        "raspunsuri": page_obj,
        "page_obj": page_obj,
        "is_paginated": paginator.num_pages > 1,
        "total_persons": total_persons,
        "confirmed_people": confirmed_people,
        "confirmed_pct": confirmed_pct,
        "declined_people": declined_people,
        "declined_count": declined_count,
        "declined_pct": declined_pct,
        "poate_people": poate_people,
        "poate_count": poate_count,
        "prezenti_count": prezenti_count,
        "last7": last7,
        "now_str": localtime(now).strftime("%d.%m.%Y %H:%M"),
        "sidebar_active": "raspunsurile_mele",
        "meniu_choices": Raspunsuri.MENIU_CHOICES,
        "raspuns_choices": Raspunsuri.RASPUNS_CHOICES,
        "grupuri_all": grupuri_all,
    }
    return render(request, "raspunsurile_mele.html", context)
