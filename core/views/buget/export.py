"""Exporturile bugetului (CSV și PDF)."""
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404

from core.models import BudgetCategory, BudgetItem
from core.services import csv_sigur
from core.services.acces import _get_selected_event, user_has_perm
from core.services.buget import _resolve_currency_code
from core.services.buget_pdf import pdf_buget
from core.services.pachete import EXPORTURI
from core.views.pachet_necesar import lipseste


@login_required
def budget_export_summary(request):
    current_invitation, _, inv_ok = _get_selected_event(request)
    if not inv_ok:
        raise Http404("Invitatia nu a fost gasita.")
    if not current_invitation or not user_has_perm(request.user, current_invitation, "view_budget"):
        raise Http404("Invitatia nu a fost gasita.")
    blocat = lipseste(request, current_invitation, EXPORTURI)  # B12
    if blocat:
        return blocat

    currency_code = _resolve_currency_code(current_invitation, request.user)
    items = (
        BudgetItem.objects.filter(category__event=current_invitation)
        .select_related("category", "vendor_ref")
        .order_by("category__order", "created_at")
    )

    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="budget-summary.csv"'
    writer = csv_sigur.writer(response)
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
    blocat = lipseste(request, category.event, EXPORTURI)  # B12
    if blocat:
        return blocat

    currency_code = _resolve_currency_code(category.event, request.user)
    items = (
        category.items.select_related("vendor_ref")
        .order_by("created_at")
    )

    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="budget-{category.id}.csv"'
    writer = csv_sigur.writer(response)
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
    current_invitation, accessible_events, inv_ok = _get_selected_event(request)
    if not inv_ok or not current_invitation:
        raise Http404
    if not user_has_perm(request.user, current_invitation, "view_budget"):
        raise Http404
    blocat = lipseste(request, current_invitation, EXPORTURI)  # B12
    if blocat:
        return blocat

    moneda = _resolve_currency_code(current_invitation, request.user)
    slug = current_invitation.link_personalizat or str(current_invitation.id)
    resp = HttpResponse(pdf_buget(current_invitation, moneda), content_type="application/pdf")
    resp["Content-Disposition"] = f'attachment; filename="buget-{slug}.pdf"'
    return resp
