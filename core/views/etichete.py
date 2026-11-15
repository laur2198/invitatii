"""
Generator etichete invitati (PDF A4).
Fiecare etichetă contine: Nume Invitat | Masă | Cod meniu
Layout: 3 coloane × 8 randuri = 24 etichete/pagina, 70×37mm per etichetă.
"""
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render

from core.models import Raspunsuri, SeatingPlan
from core.services.acces import _get_selected_event


MENIU_LABELS = {
    "standard": "Standard",
    "vegetarian": "Vegetarian",
    "vegan": "Vegan",
    "fara_gluten": "Fără gluten",
    "": "Standard",
}

# A4 layout constants (in points; 1pt = 1/72 inch)
PAGE_W = 595.27  # A4 width
PAGE_H = 841.89  # A4 height
LABEL_W = 198.42  # ~70mm
LABEL_H = 104.88  # ~37mm
COLS = 3
ROWS = 8
MARGIN_X = (PAGE_W - COLS * LABEL_W) / 2
MARGIN_Y = (PAGE_H - ROWS * LABEL_H) / 2


def _build_label_data(invitation):
    """
    Returns list of dicts: {name, masa, meniu}
    - masa from SeatingPlan.data (assigned guests)
    - falls back to '' if guest not placed
    """
    # Build masa lookup from SeatingPlan
    masa_by_rsvp = {}
    plan = SeatingPlan.objects.filter(invitatie=invitation).first()
    if plan:
        for table in (plan.data or {}).get("tables", []):
            table_name = table.get("name") or table.get("label") or "Masă"
            for guest in table.get("guests", []):
                masa_by_rsvp[str(guest.get("id", ""))] = table_name

    labels = []
    for rsvp in Raspunsuri.objects.filter(invitatie=invitation, confirmare=True).order_by("nume", "prenume"):
        full_name = " ".join(filter(None, [rsvp.nume, rsvp.prenume])) or "Invitat"
        masa = masa_by_rsvp.get(str(rsvp.id), "")
        meniu = MENIU_LABELS.get(rsvp.meniu, rsvp.meniu or "Standard")
        labels.append({"name": full_name, "masa": masa, "meniu": meniu})
    return labels


@login_required
def etichete_preview(request):
    invitation, accessible_events, ok = _get_selected_event(request)
    if not ok or not invitation:
        from django.shortcuts import redirect
        return redirect("/dashboard/")
    labels = _build_label_data(invitation)
    return render(request, "utilizator/etichete.html", {
        "invitation": invitation,
        "accessible_events": accessible_events,
        "labels": labels,
        "labels_count": len(labels),
    })


@login_required
def etichete_pdf(request):
    invitation, accessible_events, ok = _get_selected_event(request)
    if not ok or not invitation:
        return JsonResponse({"error": "not found"}, status=404)

    labels = _build_label_data(invitation)

    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas as rl_canvas
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
    except ImportError:
        return HttpResponse("reportlab not installed", status=500)

    import io

    buf = io.BytesIO()
    c = rl_canvas.Canvas(buf, pagesize=A4)
    w, h = A4  # 595.27 x 841.89

    label_w = LABEL_W
    label_h = LABEL_H
    margin_x = MARGIN_X
    margin_y = MARGIN_Y

    def draw_label(c, x, y, lw, lh, label):
        # Border
        c.setStrokeColorRGB(0.8, 0.8, 0.8)
        c.setLineWidth(0.5)
        c.rect(x, y, lw, lh)

        # Name
        c.setFillColorRGB(0.09, 0.165, 0.118)  # --primary
        c.setFont("Helvetica-Bold", 11)
        name = label["name"]
        # Truncate if too long
        max_chars = 28
        if len(name) > max_chars:
            name = name[:max_chars - 1] + "…"
        c.drawCentredString(x + lw / 2, y + lh - 22, name)

        # Separator line
        c.setStrokeColorRGB(0.34, 0.39, 0.26)  # --secondary
        c.setLineWidth(0.8)
        c.line(x + 10, y + lh - 30, x + lw - 10, y + lh - 30)

        # Table
        c.setFont("Helvetica", 9)
        c.setFillColorRGB(0.34, 0.39, 0.26)
        masa_text = label["masa"] if label["masa"] else "Neasignat"
        c.drawCentredString(x + lw / 2, y + lh - 48, f"Masă: {masa_text}")

        # Menu badge
        meniu = label["meniu"]
        badge_colors = {
            "Standard": (0.88, 0.95, 0.86),
            "Vegetarian": (0.86, 0.95, 0.88),
            "Vegan": (0.82, 0.95, 0.82),
            "Fără gluten": (0.95, 0.93, 0.82),
        }
        bg = badge_colors.get(meniu, (0.92, 0.92, 0.92))
        bw, bh = 80, 16
        bx = x + (lw - bw) / 2
        by = y + 14
        c.setFillColorRGB(*bg)
        c.roundRect(bx, by, bw, bh, 4, fill=1, stroke=0)
        c.setFillColorRGB(0.09, 0.165, 0.118)
        c.setFont("Helvetica", 8)
        c.drawCentredString(x + lw / 2, by + 5, meniu)

    idx = 0
    total = len(labels)

    while idx < total:
        for row in range(ROWS - 1, -1, -1):  # bottom-up (PDF coords)
            for col in range(COLS):
                if idx >= total:
                    break
                lx = margin_x + col * label_w
                ly = margin_y + row * label_h
                draw_label(c, lx, ly, label_w, label_h, labels[idx])
                idx += 1
            if idx >= total:
                break
        if idx < total:
            c.showPage()

    c.save()
    buf.seek(0)

    event_name = (invitation.titlu_eveniment or "etichete").replace(" ", "_")[:40]
    filename = f"etichete_{event_name}.pdf"

    response = HttpResponse(buf.read(), content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response
