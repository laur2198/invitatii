"""
Collaborator management views.
"""
import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.services.parametri import uuid_valid
from core.emails import send_collaborator_invite
from core.models import ActivityLog, EventCollaborator, Invitatie
from ._log import log_activity

from ._base import (
    _get_accessible_events,
    _get_selected_event,
    user_has_perm,
)


@login_required
def colaboratori_viewer(request):
    current_invitation, accessible_events, inv_ok = _get_selected_event(request)
    if not inv_ok:
        raise Http404("Invitatia nu a fost gasita.")
    if not current_invitation:
        messages.info(request, "Creează mai întâi o invitație pentru a gestiona colaboratorii.")
        return redirect("creare_invitatie")
    if not user_has_perm(request.user, current_invitation, "manage_collaborators"):
        messages.error(request, "Nu ai permisiunea de a gestiona colaboratorii acestui eveniment.")
        return redirect("dashboard")

    collaborators = EventCollaborator.objects.filter(
        invitation=current_invitation
    ).select_related("user").order_by("accepted", "created_at")

    PERMS_LIST = [
        ("perm_invitati",   "Invitați"),
        ("perm_buget",      "Buget"),
        ("perm_galerie",    "Galerie"),
        ("perm_plan_mese",  "Plan mese"),
        ("perm_statistici", "Statistici"),
        ("perm_checklist",  "Checklist"),
        ("perm_minisite",   "Mini-site"),
    ]

    context = {
        "sidebar_active": "colaboratori",
        "sidebar_active_invitation_id": str(current_invitation.id),
        "current_invitation": current_invitation,
        "accessible_events": accessible_events,
        "collaborators": collaborators,
        "role_choices": EventCollaborator.ROLE_CHOICES,
        "inv_query": f"inv={current_invitation.id}",
        "can_manage": True,
        "perms_list": PERMS_LIST,
    }
    return render(request, "utilizator/colaboratori.html", context)


@login_required
@require_POST
def colaborator_invita(request):
    inv_id = uuid_valid(request.POST.get("inv"))
    current_invitation = None
    if inv_id:
        accessible = _get_accessible_events(request.user)
        current_invitation = accessible.filter(id=inv_id).first()
    if not current_invitation:
        messages.error(request, "Invitatia nu a fost gasita.")
        return redirect("colaboratori")
    if not user_has_perm(request.user, current_invitation, "manage_collaborators"):
        messages.error(request, "Nu ai permisiunea necesara.")
        return redirect(f"{reverse('colaboratori')}?inv={current_invitation.id}")

    email = request.POST.get("email", "").strip().lower()
    role = request.POST.get("role", EventCollaborator.ROLE_ORGANIZER)

    if not email:
        messages.error(request, "Adresa de email este obligatorie.")
        return redirect(f"{reverse('colaboratori')}?inv={current_invitation.id}")

    try:
        validate_email(email)
    except ValidationError:
        messages.error(request, "Adresa de email nu este validă.")
        return redirect(f"{reverse('colaboratori')}?inv={current_invitation.id}")

    valid_roles = [r for r, _ in EventCollaborator.ROLE_CHOICES if r != EventCollaborator.ROLE_OWNER]
    if role not in valid_roles:
        role = EventCollaborator.ROLE_ORGANIZER

    existing = EventCollaborator.objects.filter(
        invitation=current_invitation, email=email
    ).first()
    if existing:
        messages.warning(request, f"{email} a fost deja invitat la acest eveniment.")
        return redirect(f"{reverse('colaboratori')}?inv={current_invitation.id}")

    from django.contrib.auth import get_user_model
    User = get_user_model()
    invited_user = User.objects.filter(email__iexact=email).first()

    collab = EventCollaborator.objects.create(
        invitation=current_invitation,
        user=invited_user,
        email=email,
        role=role,
        invited_by=request.user,
        accepted=False,
    )

    accept_url = request.build_absolute_uri(
        reverse("colaborator_accepta", kwargs={"token": collab.token})
    )
    inviter_name = request.user.get_full_name() or request.user.username
    send_collaborator_invite(collab, accept_url, inviter_name)

    log_activity(
        current_invitation, request.user,
        ActivityLog.ACTION_COLLAB_ADDED,
        f"Invitat: {email} ca {collab.get_role_display()}",
    )
    messages.success(request, f"Invitația a fost trimisă la {email}.")
    return redirect(f"{reverse('colaboratori')}?inv={current_invitation.id}")


@login_required
@require_POST
def colaborator_schimba_rol(request, collab_id: int):
    collab = get_object_or_404(EventCollaborator, id=collab_id)
    if not user_has_perm(request.user, collab.invitation, "manage_collaborators"):
        messages.error(request, "Nu ai permisiunea necesara.")
        return redirect(f"{reverse('colaboratori')}?inv={collab.invitation_id}")

    if collab.role == EventCollaborator.ROLE_OWNER:
        messages.error(request, "Rolul proprietarului nu poate fi schimbat.")
        return redirect(f"{reverse('colaboratori')}?inv={collab.invitation_id}")

    new_role = request.POST.get("role", "")
    valid_roles = [r for r, _ in EventCollaborator.ROLE_CHOICES if r != EventCollaborator.ROLE_OWNER]
    if new_role not in valid_roles:
        messages.error(request, "Rol invalid.")
        return redirect(f"{reverse('colaboratori')}?inv={collab.invitation_id}")

    collab.role = new_role
    collab.save(update_fields=["role"])
    messages.success(request, "Rolul a fost actualizat.")
    return redirect(f"{reverse('colaboratori')}?inv={collab.invitation_id}")


@login_required
@require_POST
def colaborator_sterge(request, collab_id: int):
    collab = get_object_or_404(EventCollaborator, id=collab_id)
    if not user_has_perm(request.user, collab.invitation, "manage_collaborators"):
        messages.error(request, "Nu ai permisiunea necesara.")
        return redirect(f"{reverse('colaboratori')}?inv={collab.invitation_id}")

    if collab.role == EventCollaborator.ROLE_OWNER:
        messages.error(request, "Proprietarul nu poate fi eliminat.")
        return redirect(f"{reverse('colaboratori')}?inv={collab.invitation_id}")

    inv_id = collab.invitation_id
    log_activity(
        collab.invitation, request.user,
        ActivityLog.ACTION_COLLAB_REMOVED,
        f"Eliminat: {collab.email}",
    )
    collab.delete()
    messages.success(request, "Colaboratorul a fost eliminat.")
    return redirect(f"{reverse('colaboratori')}?inv={inv_id}")


@login_required
def colaborator_perms_api(request, collab_id: int):
    """PATCH/POST — save granular permission toggles for a collaborator."""
    collab = get_object_or_404(EventCollaborator, id=collab_id)
    if not user_has_perm(request.user, collab.invitation, "manage_collaborators"):
        return JsonResponse({"error": "forbidden"}, status=403)
    if collab.role == EventCollaborator.ROLE_OWNER:
        return JsonResponse({"error": "Cannot edit owner permissions"}, status=400)
    try:
        data = json.loads(request.body)
    except Exception:
        return JsonResponse({"error": "bad request"}, status=400)

    PERM_FIELDS = [
        "perm_invitati", "perm_buget", "perm_galerie",
        "perm_plan_mese", "perm_statistici", "perm_checklist", "perm_minisite",
    ]
    updated = []
    for field in PERM_FIELDS:
        if field in data:
            val = data[field]
            setattr(collab, field, None if val is None else bool(val))
            updated.append(field)
    if updated:
        collab.save(update_fields=updated)
    return JsonResponse({"ok": True})


@login_required
def activitate_log(request):
    """Pagina log activitate colaboratori — filtrabil după tip acțiune, colaborator, dată."""
    import io
    from core.models import ActivityLog
    current_invitation, accessible_events, inv_ok = _get_selected_event(request)
    if not inv_ok:
        from django.http import Http404
        raise Http404
    if not current_invitation:
        from django.shortcuts import redirect as _redirect
        return _redirect("creare_invitatie")

    logs_qs = ActivityLog.objects.filter(invitation=current_invitation).select_related("user")

    # Filtre
    filtru_action = request.GET.get("action", "")
    filtru_user = (request.GET.get("user", "") or "").strip()[:100]
    filtru_zile = request.GET.get("zile", "")

    if filtru_action:
        logs_qs = logs_qs.filter(action=filtru_action)
    if filtru_user:
        logs_qs = logs_qs.filter(user_name__icontains=filtru_user)
    if filtru_zile:
        try:
            from django.utils import timezone as tz
            from datetime import timedelta
            zile = int(filtru_zile)
            logs_qs = logs_qs.filter(created_at__gte=tz.now() - timedelta(days=zile))
        except (ValueError, TypeError):
            pass

    logs = logs_qs[:500]

    # Export PDF
    if request.GET.get("format") == "pdf":
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.pdfgen import canvas as rl_canvas
        except ImportError:
            from django.http import HttpResponse
            return HttpResponse("reportlab not installed", status=500)

        buf = io.BytesIO()
        c = rl_canvas.Canvas(buf, pagesize=A4)
        w, h = A4
        PRIMARY = (0.09, 0.165, 0.118)
        SECONDARY = (0.337, 0.388, 0.259)
        MUTED = (0.357, 0.361, 0.361)
        margin = 50
        y = h - 60

        c.setFillColorRGB(*PRIMARY)
        c.setFont("Helvetica-Bold", 16)
        c.drawString(margin, y, str(current_invitation))
        y -= 20
        c.setFillColorRGB(*MUTED)
        c.setFont("Helvetica", 10)
        c.drawString(margin, y, "Log activitate colaboratori")
        y -= 20
        c.setStrokeColorRGB(*SECONDARY)
        c.setLineWidth(0.8)
        c.line(margin, y, w - margin, y)
        y -= 16

        for entry in logs:
            if y < 60:
                c.showPage()
                y = h - 60
            ts = entry.created_at.strftime("%d.%m.%Y %H:%M")
            label = ActivityLog.ACTION_LABELS.get(entry.action, entry.action)
            who = entry.user_name or "—"
            detail = entry.detail[:80] if entry.detail else ""
            c.setFillColorRGB(*MUTED)
            c.setFont("Helvetica", 8)
            c.drawString(margin, y, ts)
            c.setFillColorRGB(*PRIMARY)
            c.setFont("Helvetica-Bold", 9)
            c.drawString(margin + 72, y, who[:30])
            c.setFillColorRGB(*SECONDARY)
            c.setFont("Helvetica", 9)
            c.drawString(margin + 200, y, label)
            if detail:
                c.setFillColorRGB(*MUTED)
                c.setFont("Helvetica", 8)
                c.drawString(margin + 340, y, detail)
            c.setStrokeColorRGB(0.93, 0.93, 0.93)
            c.setLineWidth(0.3)
            c.line(margin, y - 3, w - margin, y - 3)
            y -= 14

        c.setFillColorRGB(*MUTED)
        c.setFont("Helvetica", 8)
        c.drawCentredString(w / 2, 30, "fioriuniti.ro")
        c.save()
        buf.seek(0)
        slug = current_invitation.link_personalizat or str(current_invitation.id)
        from django.http import HttpResponse
        resp = HttpResponse(buf, content_type="application/pdf")
        resp["Content-Disposition"] = f'attachment; filename="log-activitate-{slug}.pdf"'
        return resp

    action_choices = list(ActivityLog.ACTION_LABELS.items())

    return render(request, "utilizator/activitate.html", {
        "invitation": current_invitation,
        "accessible_events": accessible_events,
        "logs": logs,
        "filtru_action": filtru_action,
        "filtru_user": filtru_user,
        "filtru_zile": filtru_zile,
        "action_choices": action_choices,
        "current": "activitate",
        "sidebar_active": "colaboratori",
        "sidebar_active_invitation_id": str(current_invitation.id),
        "inv_query": f"inv={current_invitation.id}",
    })


def colaborator_accepta(request, token: str):
    collab = get_object_or_404(EventCollaborator, token=token)

    if collab.accepted:
        messages.info(request, "Această invitație a fost deja acceptată.")
        if request.user.is_authenticated:
            return redirect(f"{reverse('colaboratori')}?inv={collab.invitation_id}")
        return redirect("login")

    if request.user.is_authenticated:
        collab.user = request.user
        collab.email = collab.email or request.user.email
        collab.accepted = True
        collab.accepted_at = timezone.now()
        collab.save(update_fields=["user", "email", "accepted", "accepted_at"])
        # Notifica owner-ul ca colaboratorul a acceptat
        try:
            from core.notificari import notifica_colaborator_acceptat
            notifica_colaborator_acceptat(collab)
        except Exception:
            pass
        messages.success(
            request,
            f"Ai acceptat invitația la evenimentul \"{collab.invitation.titlu_eveniment or 'eveniment'}\" "
            f"cu rolul de {collab.get_role_display()}."
        )
        return redirect(f"{reverse('colaboratori')}?inv={collab.invitation_id}")

    import time as _time
    request.session["pending_collab_token"] = token
    request.session["pending_collab_token_ts"] = _time.time()
    messages.info(request, "Autentifică-te sau creează un cont pentru a accepta invitația.")
    return redirect(f"{reverse('login')}?next={request.path}")
