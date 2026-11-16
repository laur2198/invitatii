"""Exportul PDF al planului de mese."""
import io

from django.contrib.auth.decorators import login_required
from django.http import HttpResponse

from core.models import SeatingPlan
from core.services.acces import _get_accessible_events
from core.services.mese import _compute_seating_summary
from core.services.pachete import EXPORTURI
from core.services.parametri import uuid_valid
from core.views.pachet_necesar import lipseste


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
    blocat = lipseste(request, current_invitation, EXPORTURI)  # B12
    if blocat:
        return blocat

    plan = SeatingPlan.objects.filter(invitatie=current_invitation).first()  # B86: planul comun al invitației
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
                        x = margin + 12 + c.stringWidth(f"• {name}", "Helvetica", 10) + 6
                        c.drawString(x, y, f"(+{count - 1})")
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
