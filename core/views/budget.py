"""
Budget views: summary, categories, items, and CSV export.
"""
import csv
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import DecimalField, ExpressionWrapper, F, Max, Q, Sum
from django.db.models.functions import Coalesce
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods

from core.forms import BudgetCategoryForm, BudgetCurrencyForm, BudgetItemForm
from core.models import BudgetCategory, BudgetItem, Invitatie, Raspunsuri

from ._base import (
    _get_accessible_events,
    _get_selected_event,
    _resolve_currency_code,
    user_has_perm,
)


def _seed_budget_categories(event: Invitatie):
    if BudgetCategory.objects.filter(event=event).exists():
        return
    default_names = [
        "Reception",
        "Apparel",
        "Photography",
        "Decorations",
        "Transportation",
        "Gifts",
        "Music",
        "Flowers",
        "Stationery / Printing",
        "Other Expenses",
    ]
    categories = [
        BudgetCategory(event=event, name=name, order=index + 1)
        for index, name in enumerate(default_names)
    ]
    BudgetCategory.objects.bulk_create(categories)


@login_required
@require_http_methods(["GET", "POST"])
def budget_summary(request):
    current_invitation, accessible_events, inv_ok = _get_selected_event(request)
    if not inv_ok:
        raise Http404("Invitatia nu a fost gasita.")
    if not current_invitation:
        messages.info(request, "Creeaza mai intai o invitatie pentru a folosi bugetul.")
        return redirect("creare_invitatie")

    if not user_has_perm(request.user, current_invitation, "view_budget"):
        raise Http404("Invitatia nu a fost gasita.")

    _seed_budget_categories(current_invitation)

    if request.method == "POST":
        currency_form = BudgetCurrencyForm(request.POST, instance=current_invitation)
        if currency_form.is_valid():
            currency_form.save(update_fields=["currency"])
            messages.success(request, "Moneda bugetului a fost actualizata.")
            return redirect(f"{reverse('budget_summary')}?inv={current_invitation.id}")
    else:
        currency_form = BudgetCurrencyForm(instance=current_invitation)

    categories = (
        BudgetCategory.objects.filter(event=current_invitation)
        .order_by("order", "name")
        .annotate(
            estimated_sum=Coalesce(Sum("items__estimated_amount"), Decimal("0.00")),
            actual_sum=Coalesce(Sum("items__actual_amount"), Decimal("0.00")),
            over_under_sum=ExpressionWrapper(
                Coalesce(Sum("items__estimated_amount"), Decimal("0.00"))
                - Coalesce(Sum("items__actual_amount"), Decimal("0.00")),
                output_field=DecimalField(max_digits=10, decimal_places=2),
            ),
        )
    )

    overall_totals = BudgetItem.objects.filter(
        category__event=current_invitation
    ).aggregate(
        estimated=Coalesce(Sum("estimated_amount"), Decimal("0.00")),
        actual=Coalesce(Sum("actual_amount"), Decimal("0.00")),
    )
    overall_estimated = overall_totals["estimated"]
    overall_actual = overall_totals["actual"]
    overall_over_under = overall_estimated - overall_actual
    progress_pct = (
        (overall_actual / overall_estimated) * 100
        if overall_estimated > 0
        else Decimal("0.00")
    )

    rsvp_yes = (
        Raspunsuri.objects.filter(
            invitatie=current_invitation, confirmare=True
        ).aggregate(total=Coalesce(Sum("numar_persoane"), 0))["total"]
        or 0
    )
    cost_per_guest = (
        (overall_actual / Decimal(rsvp_yes)) if rsvp_yes else Decimal("0.00")
    )

    chart_max = Decimal("0.00")
    chart_rows = []
    for category in categories:
        chart_max = max(chart_max, category.estimated_sum, category.actual_sum)
        chart_rows.append(
            {
                "name": category.name,
                "estimated": category.estimated_sum,
                "actual": category.actual_sum,
                "estimated_pct": Decimal("0.00"),
                "actual_pct": Decimal("0.00"),
            }
        )
    if chart_max == 0:
        chart_max = Decimal("1.00")
    for row in chart_rows:
        row["estimated_pct"] = (row["estimated"] / chart_max) * 100
        row["actual_pct"] = (row["actual"] / chart_max) * 100

    currency_code = _resolve_currency_code(current_invitation, request.user)

    import json as _json
    donut_labels = []
    donut_data = []
    donut_colors = [
        "#172a1e", "#566342", "#7a8f5e", "#a3b87d", "#c9d9a0",
        "#2d4033", "#3d5545", "#8a9e6e", "#b5c990", "#d9e8b5",
    ]
    for cat in categories:
        if cat.actual_sum > 0:
            donut_labels.append(cat.name)
            donut_data.append(float(cat.actual_sum))
    donut_json = _json.dumps({
        "labels": donut_labels,
        "data": donut_data,
        "colors": donut_colors[:len(donut_data)],
    })

    context = {
        "sidebar_active": "budget",
        "current_invitation": current_invitation,
        "accessible_events": accessible_events,
        "categories": categories,
        "currency_form": currency_form,
        "currency_code": currency_code,
        "overall": {
            "estimated": overall_estimated,
            "actual": overall_actual,
            "over_under": overall_over_under,
        },
        "widgets": {
            "progress_pct": progress_pct,
            "rsvp_yes": rsvp_yes,
            "cost_per_guest": cost_per_guest,
        },
        "chart_rows": chart_rows,
        "chart_max": chart_max,
        "donut_json": donut_json,
        "inv_query": f"inv={current_invitation.id}",
    }
    context["sidebar_active_invitation_id"] = str(current_invitation.id)
    return render(request, "dashboard/budget/summary.html", context)


@login_required
def budget_category_detail(request, category_id: int):
    category = get_object_or_404(BudgetCategory, id=category_id)
    if not user_has_perm(request.user, category.event, "view_budget"):
        raise Http404("Invitatia nu a fost gasita.")

    base_items = category.items.all()
    items = base_items.select_related("vendor_ref")
    q = (request.GET.get("q") or "").strip()
    if q:
        items = items.filter(
            Q(title__icontains=q)
            | Q(vendor__icontains=q)
            | Q(vendor_ref__name__icontains=q)
        )
    sort = (request.GET.get("sort") or "").strip()
    direction = (request.GET.get("dir") or "asc").lower()
    order_prefix = "-" if direction == "desc" else ""
    if sort == "estimated":
        items = items.order_by(f"{order_prefix}estimated_amount")
    elif sort == "actual":
        items = items.order_by(f"{order_prefix}actual_amount")
    elif sort == "over":
        items = items.annotate(
            over_under=ExpressionWrapper(
                F("estimated_amount") - F("actual_amount"),
                output_field=DecimalField(max_digits=10, decimal_places=2),
            )
        ).order_by(f"{order_prefix}over_under")
    else:
        items = items.order_by("created_at")

    totals = base_items.aggregate(
        estimated=Coalesce(Sum("estimated_amount"), Decimal("0.00")),
        actual=Coalesce(Sum("actual_amount"), Decimal("0.00")),
    )
    totals["over_under"] = totals["estimated"] - totals["actual"]

    currency_code = _resolve_currency_code(category.event, request.user)
    querystring = request.GET.copy()
    querystring["inv"] = str(category.event_id)

    context = {
        "sidebar_active": "budget",
        "category": category,
        "items": items,
        "totals": totals,
        "currency_code": currency_code,
        "querystring": querystring.urlencode(),
        "search_query": q,
        "sort": sort,
        "direction": direction,
        "inv_query": f"inv={category.event_id}",
        "current_invitation": category.event,
        "accessible_events": _get_accessible_events(request.user),
    }
    context["sidebar_active_invitation_id"] = str(category.event_id)
    return render(request, "dashboard/budget/category_detail.html", context)


@login_required
@require_http_methods(["GET", "POST"])
def budget_item_create(request, category_id: int):
    category = get_object_or_404(BudgetCategory, id=category_id)
    if not user_has_perm(request.user, category.event, "edit_budget"):
        raise Http404("Invitatia nu a fost gasita.")
    return_querystring = request.GET.copy()
    return_querystring["inv"] = str(category.event_id)
    if request.method == "POST":
        form = BudgetItemForm(request.POST, request.FILES, event=category.event)
        if form.is_valid():
            item = form.save(commit=False)
            item.category = category
            item.save()
            messages.success(request, "Item adaugat in buget.")
            return redirect(
                f"{reverse('budget_category_detail', kwargs={'category_id': category.id})}?{return_querystring.urlencode()}"
            )
    else:
        form = BudgetItemForm(event=category.event)

    context = {
        "sidebar_active": "budget",
        "form": form,
        "category": category,
        "is_edit": False,
        "inv_query": f"inv={category.event_id}",
        "return_querystring": return_querystring.urlencode(),
        "current_invitation": category.event,
        "accessible_events": _get_accessible_events(request.user),
    }
    context["sidebar_active_invitation_id"] = str(category.event_id)
    return render(request, "dashboard/budget/item_form.html", context)


@login_required
@require_http_methods(["GET", "POST"])
def budget_item_edit(request, item_id: int):
    item = get_object_or_404(BudgetItem, id=item_id)
    if not user_has_perm(request.user, item.category.event, "edit_budget"):
        raise Http404("Invitatia nu a fost gasita.")
    return_querystring = request.GET.copy()
    return_querystring["inv"] = str(item.category.event_id)
    if request.method == "POST":
        form = BudgetItemForm(
            request.POST, request.FILES, instance=item, event=item.category.event
        )
        if form.is_valid():
            form.save()
            messages.success(request, "Item actualizat.")
            return redirect(
                f"{reverse('budget_category_detail', kwargs={'category_id': item.category_id})}?{return_querystring.urlencode()}"
            )
    else:
        form = BudgetItemForm(instance=item, event=item.category.event)

    context = {
        "sidebar_active": "budget",
        "form": form,
        "category": item.category,
        "item": item,
        "is_edit": True,
        "inv_query": f"inv={item.category.event_id}",
        "return_querystring": return_querystring.urlencode(),
        "current_invitation": item.category.event,
        "accessible_events": _get_accessible_events(request.user),
    }
    context["sidebar_active_invitation_id"] = str(item.category.event_id)
    return render(request, "dashboard/budget/item_form.html", context)


@login_required
@require_http_methods(["GET", "POST"])
def budget_item_delete(request, item_id: int):
    item = get_object_or_404(BudgetItem, id=item_id)
    if not user_has_perm(request.user, item.category.event, "edit_budget"):
        raise Http404("Invitatia nu a fost gasita.")
    return_querystring = request.GET.copy()
    return_querystring["inv"] = str(item.category.event_id)
    if request.method == "POST":
        category_id = item.category_id
        event_id = item.category.event_id
        item.delete()
        messages.success(request, "Item sters din buget.")
        return redirect(
            f"{reverse('budget_category_detail', kwargs={'category_id': category_id})}?{return_querystring.urlencode()}"
        )

    context = {
        "sidebar_active": "budget",
        "item": item,
        "category": item.category,
        "inv_query": f"inv={item.category.event_id}",
        "return_querystring": return_querystring.urlencode(),
        "current_invitation": item.category.event,
        "accessible_events": _get_accessible_events(request.user),
    }
    context["sidebar_active_invitation_id"] = str(item.category.event_id)
    return render(request, "dashboard/budget/confirm_delete.html", context)


@login_required
@require_http_methods(["GET", "POST"])
def budget_category_create(request):
    current_invitation, accessible_events, inv_ok = _get_selected_event(request)
    if not inv_ok:
        raise Http404("Invitatia nu a fost gasita.")
    if not current_invitation:
        messages.info(request, "Creeaza mai intai o invitatie pentru a folosi bugetul.")
        return redirect("creare_invitatie")
    if not user_has_perm(request.user, current_invitation, "edit_budget"):
        raise Http404("Invitatia nu a fost gasita.")

    if request.method == "POST":
        form = BudgetCategoryForm(request.POST)
        if form.is_valid():
            category = form.save(commit=False)
            category.event = current_invitation
            if not category.order:
                last_order = (
                    BudgetCategory.objects.filter(event=current_invitation)
                    .aggregate(max_order=Coalesce(Max("order"), 0))
                    .get("max_order")
                    or 0
                )
                category.order = last_order + 1
            category.save()
            messages.success(request, "Categoria a fost creata.")
            return redirect(f"{reverse('budget_summary')}?inv={current_invitation.id}")
    else:
        form = BudgetCategoryForm()

    currency_code = _resolve_currency_code(current_invitation, request.user)
    context = {
        "sidebar_active": "budget",
        "form": form,
        "current_invitation": current_invitation,
        "accessible_events": accessible_events,
        "currency_code": currency_code,
        "inv_query": f"inv={current_invitation.id}",
        "is_edit": False,
    }
    context["sidebar_active_invitation_id"] = str(current_invitation.id)
    return render(request, "dashboard/budget/category_form.html", context)


@login_required
@require_http_methods(["GET", "POST"])
def budget_category_edit(request, category_id: int):
    category = get_object_or_404(BudgetCategory, id=category_id)
    if not user_has_perm(request.user, category.event, "edit_budget"):
        raise Http404("Invitatia nu a fost gasita.")

    if request.method == "POST":
        form = BudgetCategoryForm(request.POST, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, "Categoria a fost actualizata.")
            return redirect(f"{reverse('budget_summary')}?inv={category.event_id}")
    else:
        form = BudgetCategoryForm(instance=category)

    currency_code = _resolve_currency_code(category.event, request.user)
    context = {
        "sidebar_active": "budget",
        "form": form,
        "category": category,
        "current_invitation": category.event,
        "accessible_events": _get_accessible_events(request.user),
        "currency_code": currency_code,
        "inv_query": f"inv={category.event_id}",
        "is_edit": True,
    }
    context["sidebar_active_invitation_id"] = str(category.event_id)
    return render(request, "dashboard/budget/category_form.html", context)


@login_required
@require_http_methods(["GET", "POST"])
def budget_category_delete(request, category_id: int):
    category = get_object_or_404(BudgetCategory, id=category_id)
    if not user_has_perm(request.user, category.event, "edit_budget"):
        raise Http404("Invitatia nu a fost gasita.")

    if request.method == "POST":
        event_id = category.event_id
        category.delete()
        messages.success(request, "Categoria a fost stearsa.")
        return redirect(f"{reverse('budget_summary')}?inv={event_id}")

    context = {
        "sidebar_active": "budget",
        "category": category,
        "current_invitation": category.event,
        "accessible_events": _get_accessible_events(request.user),
        "inv_query": f"inv={category.event_id}",
    }
    context["sidebar_active_invitation_id"] = str(category.event_id)
    return render(request, "dashboard/budget/category_confirm_delete.html", context)


def _swap_category_order(first: BudgetCategory, second: BudgetCategory):
    first.order, second.order = second.order, first.order
    first.save(update_fields=["order"])
    second.save(update_fields=["order"])


@login_required
def budget_category_move_up(request, category_id: int):
    category = get_object_or_404(BudgetCategory, id=category_id)
    if not user_has_perm(request.user, category.event, "edit_budget"):
        raise Http404("Invitatia nu a fost gasita.")

    neighbor = (
        BudgetCategory.objects.filter(event=category.event, order__lt=category.order)
        .order_by("-order")
        .first()
    )
    if neighbor:
        _swap_category_order(category, neighbor)
    return redirect(f"{reverse('budget_summary')}?inv={category.event_id}")


@login_required
def budget_category_move_down(request, category_id: int):
    category = get_object_or_404(BudgetCategory, id=category_id)
    if not user_has_perm(request.user, category.event, "edit_budget"):
        raise Http404("Invitatia nu a fost gasita.")

    neighbor = (
        BudgetCategory.objects.filter(event=category.event, order__gt=category.order)
        .order_by("order")
        .first()
    )
    if neighbor:
        _swap_category_order(category, neighbor)
    return redirect(f"{reverse('budget_summary')}?inv={category.event_id}")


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
