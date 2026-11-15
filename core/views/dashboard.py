"""
Dashboard view for authenticated users.
"""
from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.db.models import Case, Count, IntegerField, Sum, When
from django.db.models.functions import Coalesce
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.services.parametri import uuid_valid
from core.models import Invitatie, InvitatieView, Raspunsuri

from core.services.acces import ACTIVE_INV_SESSION_KEY, _get_accessible_events
from core.services.pachete import _user_can_create_event


@login_required
@require_POST
def set_active_invitation(request):
    """
    Seteaza invitatia activa in sesiune.
    Apelat de sidebar dropdown via fetch POST.
    """
    inv_id = uuid_valid(request.POST.get("inv"))
    if not inv_id:
        return JsonResponse({"ok": False, "error": "Missing inv"}, status=400)

    accessible = _get_accessible_events(request.user)
    if not accessible.filter(id=inv_id).exists():
        return JsonResponse({"ok": False, "error": "Not found"}, status=404)

    request.session[ACTIVE_INV_SESSION_KEY] = inv_id
    return JsonResponse({"ok": True, "inv": inv_id})


@login_required
def dashboard_viewer(request):
    invitatii = (
        _get_accessible_events(request.user)
        .annotate(responses_count=Count("raspunsuri"))
        .prefetch_related("raspunsuri")
        .order_by("-created_at")
    )
    accessible_ids = invitatii.values_list("id", flat=True)
    raspunsuri_qs = (
        Raspunsuri.objects.filter(invitatie_id__in=accessible_ids)
        .select_related("invitatie")
        .order_by("-created_at")
    )

    active_invites = invitatii.filter(rsvp_activ=True).count()
    total_invites = invitatii.count()
    stats = raspunsuri_qs.aggregate(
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
    )
    confirmed_people = stats["confirmed_people"] or 0
    declined_people = stats["declined_people"] or 0
    responses_without_answer = invitatii.filter(responses_count=0).count()

    total_people = confirmed_people + declined_people
    occupancy_pct = round(confirmed_people * 100 / total_people) if total_people else 0

    now_ts = timezone.now()
    last_7 = now_ts - timedelta(days=7)
    confirmed_last_7 = (
        raspunsuri_qs.filter(confirmare=True, created_at__gte=last_7).aggregate(count=Count("id"))[
            "count"
        ]
        or 0
    )
    previous_confirmed = (
        raspunsuri_qs.filter(
            confirmare=True,
            created_at__gte=last_7 - timedelta(days=7),
            created_at__lt=last_7,
        ).aggregate(count=Count("id"))["count"]
        or 0
    )
    trend_confirmed = confirmed_last_7 - previous_confirmed

    recent_activity = list(raspunsuri_qs[:5])
    latest_invites = list(invitatii[:3])

    # View stats (total across all accessible invitations)
    total_views = InvitatieView.objects.filter(
        invitatie_id__in=accessible_ids
    ).count()
    views_last_7 = InvitatieView.objects.filter(
        invitatie_id__in=accessible_ids,
        created_at__gte=last_7,
    ).count()

    get_token(request)

    profile = getattr(request.user, "profile", None)
    show_onboarding = (total_invites == 0)
    can_create, _ = _user_can_create_event(request.user)

    # Checklist "Pornit bine"
    first_inv = invitatii.first()
    checklist = {
        "has_invitation": total_invites > 0,
        "has_template": bool(first_inv and first_inv.sablon) if first_inv else False,
        "has_photo": bool(first_inv and first_inv.imagine_coperta) if first_inv else False,
        "has_rsvp": bool(first_inv and first_inv.rsvp_activ) if first_inv else False,
        "has_response": confirmed_people > 0,
    }
    checklist["done_count"] = sum(checklist.values())

    context = {
        "sidebar_active": "dashboard",
        "kpis": {
            "active": active_invites,
            "total": total_invites,
            "confirmed_people": confirmed_people,
            "declined_people": declined_people,
            "responses_without_answer": responses_without_answer,
            "occupancy_pct": occupancy_pct,
            "confirmed_last_7": confirmed_last_7,
            "trend_confirmed": trend_confirmed,
            "total_views": total_views,
            "views_last_7": views_last_7,
        },
        "recent_activity": recent_activity,
        "latest_invites": latest_invites,
        "show_onboarding": show_onboarding,
        "can_create_event": can_create,
        "checklist": checklist,
    }
    return render(request, "utilizator/dashboard.html", context)
