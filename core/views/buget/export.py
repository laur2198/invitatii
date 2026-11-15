"""Exporturile bugetului (CSV și PDF)."""
import csv
from decimal import Decimal
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.db.models.functions import Coalesce
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404
from core.models import BudgetCategory, BudgetItem
from core.services.acces import _get_selected_event, user_has_perm
from core.services.buget import _resolve_currency_code


@login_required
def budget_export_summary(request):
    current_invitation, _, inv_ok = _get_selected_event(request)
    if not inv_ok:
        raise Http404("Invitatia nu a fost gasita.")
    if not current_invitation or not user_has_perm(request.user, current_invitation, "view_budget"):
        raise Http404("Invitatia nu a fost gasita.")

    currency_code = _resolve_currency_code(current_invitation, request.user)
    items = (
        BudgetItem.objects.filter(category__event=current_invitation)
        .select_related("category", "vendor_ref")
        .order_by("category__order", "created_at")
    )

    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="budget-summary.csv"'
    writer = csv.writer(response)
    writer.writerow(
        ["currency", "category", "title", "vendor", "estimated", "actual", "over_under"]
    )
    for item in items:
        vendor_name = item.vendor_ref.name if item.vendor_ref else item.vendor
        writer.writerow(
            [
                currency_code,
                item.category.name,
                item.title,
                vendor_name,
                item.estimated_amount,
                item.actual_amount,
                item.over_under,
            ]
        )
    return response


@login_required
def budget_export_category(request, category_id: int):
    category = get_object_or_404(BudgetCategory, id=category_id)
    if not user_has_perm(request.user, category.event, "view_budget"):
        raise Http404("Invitatia nu a fost gasita.")

    currency_code = _resolve_currency_code(category.event, request.user)
    items = (
        category.items.select_related("vendor_ref")
        .order_by("created_at")
    )

    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="budget-{category.id}.csv"'
    writer = csv.writer(response)
    writer.writerow(
        ["currency", "category", "title", "vendor", "estimated", "actual", "over_under"]
    )
    for item in items:
        vendor_name = item.vendor_ref.name if item.vendor_ref else item.vendor
        writer.writerow(
            [
                currency_code,
                category.name,
                item.title,
                vendor_name,
                item.estimated_amount,
                item.actual_amount,
                item.over_under,
            ]
        )
    return response


@login_required
def budget_export_pdf(request):
    """Export raport buget complet ca PDF A4."""
    import io as _io
    current_invitation, accessible_events, inv_ok = _get_selected_event(request)
    if not inv_ok or not current_invitation:
        raise Http404

    if not user_has_perm(request.user, current_invitation, "view_budget"):
        raise Http404

    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas as rl_canvas
    except ImportError:
        return HttpResponse("reportlab not installed", status=500)

    currency_code = _resolve_currency_code(current_invitation, request.user)

    categories = (
        BudgetCategory.objects.filter(event=current_invitation)
        .order_by("order", "name")
        .annotate(
            estimated_sum=Coalesce(Sum("items__estimated_amount"), Decimal("0.00")),
            actual_sum=Coalesce(Sum("items__actual_amount"), Decimal("0.00")),
        )
    )

    overall = BudgetItem.objects.filter(category__event=current_invitation).aggregate(
        estimated=Coalesce(Sum("estimated_amount"), Decimal("0.00")),
        actual=Coalesce(Sum("actual_amount"), Decimal("0.00")),
    )

    buf = _io.BytesIO()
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

    c.setFillColorRGB(*PRIMARY)
    c.setFont("Helvetica-Bold", 18)
    c.drawString(margin, y, str(current_invitation))
    y -= 20
    c.setFillColorRGB(*MUTED)
    c.setFont("Helvetica", 10)
    c.drawString(margin, y, f"Raport buget · {currency_code}")
    y -= 20

    c.setStrokeColorRGB(*SECONDARY)
    c.setLineWidth(1)
    c.line(margin, y, w - margin, y)
    y -= 20

    c.setFillColorRGB(*PRIMARY)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(margin, y, f"Total estimat: {overall['estimated']:,.2f} {currency_code}")
    y -= 16
    c.drawString(margin, y, f"Total cheltuit: {overall['actual']:,.2f} {currency_code}")
    y -= 16
    diff = overall["estimated"] - overall["actual"]
    if diff >= 0:
        c.setFillColorRGB(0.1, 0.42, 0.24)
    else:
        c.setFillColorRGB(0.73, 0.1, 0.1)
    c.drawString(margin, y, f"Diferenta: {diff:+,.2f} {currency_code}")
    y -= 30

    c.setFillColorRGB(*PRIMARY)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(margin, y, "Categorii")
    y -= 16

    c.setStrokeColorRGB(0.85, 0.85, 0.85)
    c.setLineWidth(0.5)
    c.line(margin, y, w - margin, y)
    y -= 14

    col_name = margin
    col_est = w - margin - 220
    col_act = w - margin - 110
    col_diff_x = w - margin - 10

    c.setFillColorRGB(*SECONDARY)
    c.setFont("Helvetica-Bold", 9)
    c.drawString(col_name, y, "Categorie")
    c.drawRightString(col_est, y, "Estimat")
    c.drawRightString(col_act, y, "Cheltuit")
    c.drawRightString(col_diff_x, y, "Diferenta")
    y -= 14

    for cat in categories:
        new_page_if_needed()
        diff_cat = cat.estimated_sum - cat.actual_sum
        c.setFillColorRGB(*PRIMARY)
        c.setFont("Helvetica", 10)
        c.drawString(col_name, y, cat.name[:42])
        c.setFillColorRGB(*MUTED)
        c.drawRightString(col_est, y, f"{cat.estimated_sum:,.2f}")
        c.drawRightString(col_act, y, f"{cat.actual_sum:,.2f}")
        if diff_cat >= 0:
            c.setFillColorRGB(0.1, 0.42, 0.24)
        else:
            c.setFillColorRGB(0.73, 0.1, 0.1)
        c.drawRightString(col_diff_x, y, f"{diff_cat:+,.2f}")
        c.setStrokeColorRGB(0.92, 0.92, 0.92)
        c.setLineWidth(0.3)
        c.line(margin, y - 4, w - margin, y - 4)
        y -= 18

    c.setFillColorRGB(*MUTED)
    c.setFont("Helvetica", 8)
    c.drawCentredString(w / 2, 30, "fioriuniti.ro")

    c.save()
    buf.seek(0)
    slug = current_invitation.link_personalizat or str(current_invitation.id)
    resp = HttpResponse(buf, content_type="application/pdf")
    resp["Content-Disposition"] = f'attachment; filename="buget-{slug}.pdf"'
    return resp
