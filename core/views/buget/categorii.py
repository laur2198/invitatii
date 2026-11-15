"""Categoriile de buget: detaliu, creare, editare, ștergere, ordonare."""
from decimal import Decimal
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import DecimalField, ExpressionWrapper, F, Max, Q, Sum
from django.db.models.functions import Coalesce
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods
from core.forms import BudgetCategoryForm
from core.models import BudgetCategory
from core.services.acces import _get_accessible_events, _get_selected_event, user_has_perm
from core.services.buget import _resolve_currency_code

from .sumar import budget_summary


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
