"""Articolele de buget: creare, editare, ștergere."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods
from core.forms import BudgetItemForm
from core.models import BudgetCategory, BudgetItem
from core.services.acces import _get_accessible_events, user_has_perm

from .categorii import budget_category_detail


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
