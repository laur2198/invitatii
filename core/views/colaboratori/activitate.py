"""Jurnalul de activitate al colaboratorilor (filtre, export)."""
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import redirect, render
from django.utils import timezone
from core.models import ActivityLog
from core.services.acces import _get_selected_event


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
