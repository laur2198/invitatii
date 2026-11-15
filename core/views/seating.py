"""
Seating arrangement views.
"""
import io
import json

from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_http_methods

from core.services.parametri import uuid_valid
from core.models import Invitatie, Raspunsuri, SeatingPlan

from core.services.acces import _get_accessible_events, user_can_access_event
from core.services.mese import _compute_seating_summary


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


@login_required
def mese_export_pdf(request):
    """Export plan mese ca PDF A4 — plan complet + listă per masă."""
    invitatii_qs = _get_accessible_events(request.user)
    requested_inv = uuid_valid(request.GET.get("inv"))
    current_invitation = None
    if requested_inv:
        current_invitation = invitatii_qs.filter(id=requested_inv).first()
    if not current_invitation:
        current_invitation = invitatii_qs.first()
    if not current_invitation:
        from django.http import Http404
        raise Http404

    plan = SeatingPlan.objects.filter(owner=request.user, invitatie=current_invitation).first()
    plan_data = (plan.data or {}) if plan else {}
    tables = plan_data.get("tables", [])
    unassigned = plan_data.get("unassigned", [])

    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas as rl_canvas
    except ImportError:
        return HttpResponse("reportlab not installed", status=500)

    buf = io.BytesIO()
    c = rl_canvas.Canvas(buf, pagesize=A4)
    w, h = A4

    PRIMARY = (0.09, 0.165, 0.118)
    SECONDARY = (0.337, 0.388, 0.259)
    MUTED = (0.357, 0.361, 0.361)
    margin = 50
    y = h - 60

    def new_page_if_needed():
        nonlocal y
        if y < 80:
            c.showPage()
            y = h - 60

    # Title
    c.setFillColorRGB(*PRIMARY)
    c.setFont("Helvetica-Bold", 18)
    c.drawString(margin, y, str(current_invitation))
    y -= 20
    c.setFillColorRGB(*MUTED)
    c.setFont("Helvetica", 10)
    c.drawString(margin, y, "Plan de aszare la mese")
    y -= 20

    c.setStrokeColorRGB(*SECONDARY)
    c.setLineWidth(1)
    c.line(margin, y, w - margin, y)
    y -= 20

    summary = _compute_seating_summary(plan_data)
    c.setFillColorRGB(*MUTED)
    c.setFont("Helvetica", 10)
    c.drawString(margin, y, f"Total invitati: {summary.get('total_guests', 0)} | "
                             f"Asezati: {summary.get('assigned_guests', 0)} | "
                             f"Neasezati: {summary.get('unassigned_guests', 0)}")
    y -= 28

    if not tables:
        c.setFillColorRGB(*MUTED)
        c.setFont("Helvetica-Oblique", 11)
        c.drawString(margin, y, "Nicio masa configurata.")
    else:
        for table in tables:
            new_page_if_needed()
            t_name = table.get("name") or table.get("label") or "Masa"
            t_cap = table.get("capacity", "?")
            guests = table.get("guests", [])

            # Table header
            c.setFillColorRGB(*SECONDARY)
            c.roundRect(margin, y - 4, w - 2 * margin, 20, 4, fill=1, stroke=0)
            c.setFillColorRGB(1, 1, 1)
            c.setFont("Helvetica-Bold", 10)
            c.drawString(margin + 8, y + 4, f"{t_name}  ({len(guests)}/{t_cap} locuri)")
            y -= 22

            if guests:
                for g in guests:
                    new_page_if_needed()
                    name = g.get("name", "Invitat")
                    count = g.get("count", 1)
                    c.setFillColorRGB(*PRIMARY)
                    c.setFont("Helvetica", 10)
                    c.drawString(margin + 12, y, f"• {name}")
                    if count > 1:
                        c.setFillColorRGB(*MUTED)
                        c.setFont("Helvetica", 9)
                        c.drawString(margin + 12 + c.stringWidth(f"• {name}", "Helvetica", 10) + 6, y, f"(+{count - 1})")
                    y -= 14
            else:
                c.setFillColorRGB(*MUTED)
                c.setFont("Helvetica-Oblique", 9)
                c.drawString(margin + 12, y, "Niciun invitat asezat")
                y -= 14

            y -= 8

        if unassigned:
            new_page_if_needed()
            c.setFillColorRGB(0.73, 0.1, 0.1)
            c.setFont("Helvetica-Bold", 11)
            c.drawString(margin, y, f"Neasezati ({len(unassigned)})")
            y -= 16
            for g in unassigned:
                new_page_if_needed()
                c.setFillColorRGB(*MUTED)
                c.setFont("Helvetica", 10)
                c.drawString(margin + 12, y, f"• {g.get('name', 'Invitat')}")
                y -= 14

    c.setFillColorRGB(*MUTED)
    c.setFont("Helvetica", 8)
    c.drawCentredString(w / 2, 30, "fioriuniti.ro")

    c.save()
    buf.seek(0)
    slug = current_invitation.link_personalizat or str(current_invitation.id)
    resp = HttpResponse(buf, content_type="application/pdf")
    resp["Content-Disposition"] = f'attachment; filename="plan-mese-{slug}.pdf"'
    return resp
