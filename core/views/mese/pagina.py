"""Pagina de organizare a meselor și API-ul de salvare."""
import json

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_http_methods

from core.models import Invitatie, Raspunsuri, SeatingPlan
from core.services.acces import _get_accessible_events, user_can_access_event
from core.services.mese import _compute_seating_summary
from core.services.parametri import uuid_valid


@login_required
def organizare_mese_viewer(request):
    invitatii_queryset = _get_accessible_events(request.user).order_by("created_at")
    available_invitations = []
    invitation_lookup = {}
    for inv in invitatii_queryset:
        label = str(inv)
        invitation_lookup[str(inv.id)] = inv
        available_invitations.append({"id": str(inv.id), "label": label})
    requested_inv = request.GET.get("inv")
    current_invitation = None
    if requested_inv and requested_inv in invitation_lookup:
        current_invitation = invitation_lookup[requested_inv]
    if not current_invitation:
        current_invitation = invitatii_queryset.first()
    current_invitation_id = str(current_invitation.id) if current_invitation else ""

    if not current_invitation:
        return render(request, "utilizator/organizare_mese.html", {
            "sidebar_active": "organizare_mese",
            "initial_state_data": {"tables": [], "unassigned": []},
            "summary": _compute_seating_summary({}),
            "available_invitations": [],
            "current_invitation": None,
            "current_invitation_id": "",
            "has_invitation": False,
        })

    confirmed_base_qs = Raspunsuri.objects.filter(invitatie=current_invitation, confirmare=True)
    confirmed_guests_qs = confirmed_base_qs.select_related("invitatie").order_by(
        "invitatie__data_nunti", "nume", "prenume"
    )

    confirmed = []
    for guest in confirmed_guests_qs:
        name = " ".join(filter(None, [guest.nume, guest.prenume])) or "Invitat"
        group = guest.invitatie.oras or "Invitați confirmați"
        count = max(1, guest.numar_persoane or 1)
        confirmed.append(
            {
                "id": str(guest.id),
                "name": name,
                "group": group,
                "count": count,
            }
        )

    plan, created = SeatingPlan.objects.get_or_create(
        owner=request.user,
        invitatie=current_invitation,
        defaults={"data": {"tables": [], "unassigned": confirmed}},
    )
    plan_data = plan.data or {"tables": [], "unassigned": []}
    plan_data.setdefault("tables", [])
    plan_data.setdefault("unassigned", [])

    db_by_id = {guest["id"]: guest for guest in confirmed}
    seen_ids = set()
    plan_modified = created

    for table in plan_data["tables"]:
        table["guests"] = table.get("guests", [])
        new_guests = []
        for guest in table["guests"]:
            guest_id = str(guest.get("id"))
            info = db_by_id.get(guest_id)
            if not info:
                plan_modified = True
                continue
            merged = {
                "id": guest_id,
                "name": info["name"],
                "group": info["group"],
                "count": info["count"],
            }
            if guest != merged:
                plan_modified = True
            new_guests.append(merged)
            seen_ids.add(guest_id)
        table["guests"] = new_guests

    new_unassigned = []
    for guest in plan_data["unassigned"]:
        guest_id = str(guest.get("id"))
        info = db_by_id.get(guest_id)
        if not info or guest_id in seen_ids:
            if info is None:
                plan_modified = True
            continue
        merged = {
            "id": guest_id,
            "name": info["name"],
            "group": info["group"],
            "count": info["count"],
        }
        if guest != merged:
            plan_modified = True
        new_unassigned.append(merged)
        seen_ids.add(guest_id)

    for guest in confirmed:
        if guest["id"] not in seen_ids:
            new_unassigned.append(guest)
            seen_ids.add(guest["id"])
            plan_modified = True

    plan_data["unassigned"] = new_unassigned

    summary = _compute_seating_summary(plan_data)

    if plan_modified:
        plan.data = plan_data
        plan.save(update_fields=["data", "updated_at"])

    context = {
        "sidebar_active": "organizare_mese",
        "initial_state_data": plan_data,
        "summary": summary,
        "available_invitations": available_invitations,
        "current_invitation": current_invitation,
        "current_invitation_id": current_invitation_id,
        "has_invitation": current_invitation is not None,
    }
    if current_invitation:
        context["sidebar_active_invitation_id"] = str(current_invitation.id)
    return render(request, "utilizator/organizare_mese.html", context)


@login_required
@require_http_methods(["GET", "POST"])
def organizare_mese_api(request):
    invitation_id = request.GET.get("inv") or request.POST.get("inv") or None
    invitation = None
    if invitation_id:
        invitation_id = uuid_valid(invitation_id)
        if not invitation_id:
            return JsonResponse({"error": "Invitația nu a fost găsită"}, status=404)
        try:
            invitation = Invitatie.objects.get(id=invitation_id)
        except Invitatie.DoesNotExist:
            return JsonResponse({"error": "Invitația nu a fost găsită"}, status=404)
        if not user_can_access_event(request.user, invitation):
            return JsonResponse({"error": "Invitația nu a fost găsită"}, status=404)

    plan, _ = SeatingPlan.objects.get_or_create(
        owner=request.user,
        invitatie=invitation,
        defaults={"data": {"tables": [], "unassigned": []}},
    )

    if request.method == "GET":
        data = plan.data or {"tables": [], "unassigned": []}
        return JsonResponse({"data": data, "summary": _compute_seating_summary(data)})

    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"error": "Invalid JSON payload"}, status=400)

    data = payload.get("data")
    if not isinstance(data, dict):
        return JsonResponse({"error": "Invalid data format"}, status=400)

    data.setdefault("tables", [])
    data.setdefault("unassigned", [])
    plan.data = data
    plan.save(update_fields=["data", "updated_at"])

    return JsonResponse({"ok": True, "summary": _compute_seating_summary(data)})
