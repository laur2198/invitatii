"""
RSVP response views.
"""
import csv
from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Case, Count, IntegerField, Q, Sum, When
from django.db.models.functions import Coalesce
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.utils.timezone import localtime

RSVP_PAGE_SIZE = 50

from core.models import ActivityLog, GrupInvitati, Invitatie, Raspunsuri

from core.services.rsvp import _parse_confirmare, _parse_positive_int
from core.services.acces import _get_accessible_events, _get_selected_event, user_can_access_event


from urllib.parse import urlencode
from uuid import UUID as _UUID

from core.services.rsvp import _process_rsvp_submission


def _get_inv_by_slug_or_id(slug_or_id: str):
    inv = Invitatie.objects.filter(link_personalizat=slug_or_id).first()
    if not inv:
        try:
            _ = _UUID(slug_or_id)
            inv = Invitatie.objects.filter(id=slug_or_id).first()
        except ValueError:
            pass
    return inv


def rsvp_confirmare(request, slug_or_id: str):
    """
    POST: Process RSVP submission, then redirect to GET confirmation page.
    GET:  Show the confirmation/thank-you page (rsvp_confirmare.html).
    """
    inv = _get_inv_by_slug_or_id(slug_or_id)
    if not inv:
        raise Http404("Invitatia nu a fost gasita.")

    if request.method == "POST":
        # _process_rsvp_submission handles validation, saving, notifications.
        # On success it returns a redirect we ignore; on error it returns None.
        result = _process_rsvp_submission(
            request,
            inv,
            "rsvp_confirmare",
            {"slug_or_id": slug_or_id},
        )
        if result is None:
            # Validation errors — go back to invitation
            return redirect("inv_publica", slug_or_id=slug_or_id)

        # Build GET confirmation URL with result context
        raspuns = (request.POST.get("raspuns") or "").strip().lower()
        nr = (request.POST.get("numar_persoane") or "1").strip()
        meniu = (request.POST.get("meniu") or "").strip()
        qs = urlencode({"raspuns": raspuns, "nr": nr, "meniu": meniu})
        from django.urls import reverse
        base = reverse("rsvp_confirmare", kwargs={"slug_or_id": slug_or_id})
        return redirect(f"{base}?{qs}")

    # GET — show confirmation/thank-you page
    raspuns = (request.GET.get("raspuns") or "").strip().lower()
    nr_raw = (request.GET.get("nr") or "1").strip()
    meniu = (request.GET.get("meniu") or "").strip()

    try:
        numar_persoane = max(1, int(nr_raw))
    except (ValueError, TypeError):
        numar_persoane = 1

    meniu_labels = dict(Raspunsuri.MENIU_CHOICES)
    meniu_display = meniu_labels.get(meniu, "")

    inv_slug = inv.link_personalizat or str(inv.id)
    from django.urls import reverse
    inv_url = reverse("inv_publica", kwargs={"slug_or_id": inv_slug})

    event_name = str(inv)

    context = {
        "raspuns": raspuns,
        "inv": event_name,
        "numar_persoane": numar_persoane,
        "meniu": meniu,
        "meniu_display": meniu_display,
        "inv_url": inv_url,
    }
    return render(request, "rsvp_confirmare.html", context)


@login_required
def raspunsurile_mele(request):
    """Review RSVP responses, allow manual additions, and export CSV."""
    if request.method == "POST":
        invitatie_id = request.POST.get("invitatie_id")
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
    if current_invitation:
        base_filter = {"invitatie": current_invitation}
    else:
        base_filter = {"invitatie_id__in": accessible_inv_ids}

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
    if grup_id:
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
        writer = csv.writer(response)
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
    except Exception:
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


@login_required
@require_POST
def delete_raspuns(request, pk):
    r = get_object_or_404(Raspunsuri, pk=pk)
    if not user_can_access_event(request.user, r.invitatie):
        raise Http404
    from ._log import log_activity
    name = " ".join(filter(None, [r.prenume, r.nume])) or r.email or "invitat"
    log_activity(r.invitatie, request.user, ActivityLog.ACTION_RSVP_DELETED, f"Șters: {name}")
    r.delete()
    next_url = request.POST.get("next") or "raspunsurile_mele"
    # next_url may be a full path or a name
    if next_url.startswith("/"):
        from django.http import HttpResponseRedirect
        return HttpResponseRedirect(next_url)
    return redirect("raspunsurile_mele")


@login_required
def edit_raspuns(request, pk):
    r = get_object_or_404(Raspunsuri, pk=pk)
    if not user_can_access_event(request.user, r.invitatie):
        raise Http404

    if request.method == "POST":
        raspuns_raw = (request.POST.get("raspuns") or r.raspuns).strip().lower()
        valid = {Raspunsuri.RASPUNS_DA, Raspunsuri.RASPUNS_NU, Raspunsuri.RASPUNS_POATE}
        if raspuns_raw not in valid:
            raspuns_raw = r.raspuns
        r.raspuns = raspuns_raw
        r.confirmare = raspuns_raw == Raspunsuri.RASPUNS_DA
        r.prenume = (request.POST.get("prenume") or r.prenume).strip()
        r.nume = (request.POST.get("nume") or r.nume).strip()
        r.email = (request.POST.get("email") or "").strip()
        r.numar_persoane = _parse_positive_int(
            (request.POST.get("numar_persoane") or "").strip(), default=r.numar_persoane
        )
        meniu = (request.POST.get("meniu") or "").strip()
        if meniu in dict(Raspunsuri.MENIU_CHOICES):
            r.meniu = meniu
        r.alergii = (request.POST.get("alergii") or "").strip()
        r.mesaj = (request.POST.get("mesaj") or "").strip()
        r.save()
        # Update group memberships
        grup_ids = request.POST.getlist("grupuri[]")
        valid_grupuri = GrupInvitati.objects.filter(pk__in=grup_ids, invitatie=r.invitatie)
        r.grupuri.set(valid_grupuri)
        next_url = request.POST.get("next") or ""
        if next_url.startswith("/"):
            from django.http import HttpResponseRedirect
            return HttpResponseRedirect(next_url)
        return redirect("raspunsurile_mele")

    # GET: return JSON for modal population
    grupuri_inv = list(GrupInvitati.objects.filter(invitatie=r.invitatie).values("id", "nume", "culoare"))
    grupuri_sel = list(r.grupuri.values_list("id", flat=True))
    return JsonResponse({
        "id": str(r.pk),
        "prenume": r.prenume,
        "nume": r.nume,
        "email": r.email,
        "raspuns": r.raspuns,
        "numar_persoane": r.numar_persoane,
        "meniu": r.meniu,
        "alergii": r.alergii,
        "mesaj": r.mesaj,
        "grupuri_disponibile": grupuri_inv,
        "grupuri_selectate": grupuri_sel,
    })


@login_required
@require_POST
def toggle_present(request, pk):
    r = get_object_or_404(Raspunsuri, pk=pk)
    if not user_can_access_event(request.user, r.invitatie):
        raise Http404
    r.is_present = not r.is_present
    r.save(update_fields=["is_present"])
    if r.is_present:
        from ._log import log_activity
        name = " ".join(filter(None, [r.prenume, r.nume])) or "invitat"
        log_activity(r.invitatie, request.user, ActivityLog.ACTION_RSVP_PRESENT, f"Prezent: {name}")
    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return JsonResponse({"is_present": r.is_present})
    next_url = request.POST.get("next") or ""
    if next_url.startswith("/"):
        from django.http import HttpResponseRedirect
        return HttpResponseRedirect(next_url)
    return redirect("raspunsurile_mele")
