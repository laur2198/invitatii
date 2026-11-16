"""
Faza 5.4 — Timeline / Desfășurător eveniment.
"""
import io
import json

from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_POST

from core.models import MomentEveniment
from core.services.acces import _get_accessible_events, _get_selected_event
from core.services.galerie_publica import galerie_deblocata
from core.services.pachete import EXPORTURI
from core.services.parametri import uuid_valid
from core.services.publicare import invitatie_vizibila
from core.views.decoratori import noindex
from core.views.pachet_necesar import lipseste


@login_required
def timeline_viewer(request):
    inv, accessible, found = _get_selected_event(request)
    if not found or not inv:
        raise Http404

    momente = MomentEveniment.objects.filter(invitation=inv)
    return render(request, "utilizator/timeline.html", {
        "invitation": inv,
        "available_invitations": accessible,
        "momente": momente,
        "current": "timeline",
    })


def _get_inv_from_body(request):
    try:
        data = json.loads(request.body)
    except (json.JSONDecodeError, AttributeError):
        data = {}
    inv_id = uuid_valid(data.get("inv") or request.GET.get("inv"))
    if not inv_id:
        return None, data
    accessible = _get_accessible_events(request.user)
    inv = accessible.filter(id=inv_id).first()
    return inv, data


@login_required
@require_POST
def timeline_moment_create(request):
    inv, data = _get_inv_from_body(request)
    if not inv:
        return JsonResponse({"error": "Invitație invalidă"}, status=400)

    titlu = (data.get("titlu") or "").strip()
    ora_raw = (data.get("ora") or "").strip()
    if not titlu or not ora_raw:
        return JsonResponse({"error": "Titlul și ora sunt obligatorii"}, status=400)

    try:
        from datetime import datetime
        ora = datetime.strptime(ora_raw, "%H:%M").time()
    except ValueError:
        return JsonResponse({"error": "Format oră invalid (HH:MM)"}, status=400)

    last_order = (MomentEveniment.objects.filter(invitation=inv).order_by("-order")
                  .values_list("order", flat=True).first() or 0)
    moment = MomentEveniment.objects.create(
        invitation=inv,
        titlu=titlu,
        ora=ora,
        descriere=(data.get("descriere") or "").strip(),
        responsabil=(data.get("responsabil") or "").strip(),
        order=last_order + 1,
    )
    return JsonResponse(_serialize(moment), status=201)


@login_required
@require_http_methods(["POST", "DELETE"])
def timeline_moment_edit(request, moment_id):
    moment = get_object_or_404(MomentEveniment, id=moment_id)
    accessible = _get_accessible_events(request.user)
    if not accessible.filter(id=moment.invitation_id).exists():
        return JsonResponse({"error": "Acces interzis"}, status=403)

    if request.method == "DELETE":
        moment.delete()
        return JsonResponse({"ok": True})

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Date invalide"}, status=400)

    if "titlu" in data:
        moment.titlu = data["titlu"].strip() or moment.titlu
    if "ora" in data:
        try:
            from datetime import datetime
            moment.ora = datetime.strptime(data["ora"], "%H:%M").time()
        except ValueError:
            pass
    if "descriere" in data:
        moment.descriere = data["descriere"].strip()
    if "responsabil" in data:
        moment.responsabil = data["responsabil"].strip()
    moment.save()
    return JsonResponse(_serialize(moment))


def _serialize(m):
    return {
        "id": m.id,
        "titlu": m.titlu,
        "ora": m.ora.strftime("%H:%M"),
        "descriere": m.descriere,
        "responsabil": m.responsabil,
        "order": m.order,
    }


@login_required
def timeline_export_pdf(request):
    """Export desfășurător eveniment ca PDF A4 — pentru nași/fotograf/echipă."""
    inv, accessible, found = _get_selected_event(request)
    if not found or not inv:
        raise Http404
    blocat = lipseste(request, inv, EXPORTURI)  # B12
    if blocat:
        return blocat

    momente = MomentEveniment.objects.filter(invitation=inv)

    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas as rl_canvas
    except ImportError:
        return HttpResponse("reportlab not installed", status=500)

    buf = io.BytesIO()
    c = rl_canvas.Canvas(buf, pagesize=A4)
    w, h = A4

    PRIMARY = (0.09, 0.165, 0.118)    # #172a1e
    SECONDARY = (0.337, 0.388, 0.259) # #566342
    MUTED = (0.357, 0.361, 0.361)     # #5b5c5c

    margin = 50
    y = h - 60

    # Title
    c.setFillColorRGB(*PRIMARY)
    c.setFont("Helvetica-Bold", 20)
    title = str(inv)
    c.drawString(margin, y, title)
    y -= 22

    c.setFillColorRGB(*MUTED)
    c.setFont("Helvetica", 10)
    c.drawString(margin, y, "Desfășurătorul evenimentului")
    y -= 24

    # Separator
    c.setStrokeColorRGB(*SECONDARY)
    c.setLineWidth(1)
    c.line(margin, y, w - margin, y)
    y -= 20

    if not momente:
        c.setFillColorRGB(*MUTED)
        c.setFont("Helvetica-Oblique", 11)
        c.drawString(margin, y, "Niciun moment adăugat.")
    else:
        for m in momente:
            if y < 80:
                c.showPage()
                y = h - 60

            # Time badge
            c.setFillColorRGB(*SECONDARY)
            c.roundRect(margin, y - 4, 52, 18, 4, fill=1, stroke=0)
            c.setFillColorRGB(1, 1, 1)
            c.setFont("Helvetica-Bold", 10)
            c.drawCentredString(margin + 26, y + 4, m.ora.strftime("%H:%M"))

            # Title
            c.setFillColorRGB(*PRIMARY)
            c.setFont("Helvetica-Bold", 12)
            c.drawString(margin + 62, y + 4, m.titlu[:70])

            y -= 18

            if m.descriere:
                c.setFillColorRGB(*MUTED)
                c.setFont("Helvetica", 9)
                desc = m.descriere[:120]
                c.drawString(margin + 62, y + 4, desc)
                y -= 14

            if m.responsabil:
                c.setFillColorRGB(*SECONDARY)
                c.setFont("Helvetica-Oblique", 9)
                c.drawString(margin + 62, y + 4, f"👤 {m.responsabil}")
                y -= 14

            # Dot on timeline
            c.setFillColorRGB(*SECONDARY)
            c.circle(margin + 6, y + 18, 3, fill=1, stroke=0)

            # Vertical line segment
            c.setStrokeColorRGB(*SECONDARY)
            c.setLineWidth(0.8)
            c.line(margin + 6, y + 14, margin + 6, y + 18)

            y -= 10

    # Footer
    c.setFillColorRGB(*MUTED)
    c.setFont("Helvetica", 8)
    c.drawCentredString(w / 2, 30, "fioriuniti.ro")

    c.save()
    buf.seek(0)

    slug = inv.link_personalizat or str(inv.id)
    resp = HttpResponse(buf, content_type="application/pdf")
    resp["Content-Disposition"] = f'attachment; filename="desfasurator-{slug}.pdf"'
    return resp


@noindex
def timeline_public(request, slug_or_id):
    """Pagină publică read-only pentru desfășuratorul evenimentului — aceleași reguli ca invitația:
    nepublicată = 404 pentru public (S7), cu parolă = după deblocare (B82), fără indexare (B80)."""
    inv = invitatie_vizibila(request, slug_or_id)  # B82: și un id care nu e UUID → 404, nu 500
    if inv is None:
        raise Http404
    if not galerie_deblocata(request, inv):  # invitația cu parolă trebuie deblocată întâi
        return redirect("inv_publica", slug_or_id=slug_or_id)

    momente = MomentEveniment.objects.filter(invitation=inv)
    return render(request, "utilizator/timeline_public.html", {
        "invitation": inv,
        "momente": momente,
    })
