"""Sumarul bugetului (cu categoriile implicite la prima deschidere)."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods

from core.forms import BudgetCurrencyForm
from core.services.acces import _get_selected_event, user_has_perm
from core.services.buget import _resolve_currency_code, seed_categorii_implicite, sumar_buget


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

    seed_categorii_implicite(current_invitation)

    if request.method == "POST":
        currency_form = BudgetCurrencyForm(request.POST, instance=current_invitation)
        if currency_form.is_valid():
            invitatie = currency_form.save(commit=False)
            invitatie.save(update_fields=["currency"])
            messages.success(request, "Moneda bugetului a fost actualizata.")
            return redirect(f"{reverse('budget_summary')}?inv={current_invitation.id}")
    else:
        currency_form = BudgetCurrencyForm(instance=current_invitation)

    context = {
        **sumar_buget(current_invitation),
        "sidebar_active": "budget",
        "current_invitation": current_invitation,
        "accessible_events": accessible_events,
        "currency_form": currency_form,
        "currency_code": _resolve_currency_code(current_invitation, request.user),
        "inv_query": f"inv={current_invitation.id}",
        "sidebar_active_invitation_id": str(current_invitation.id),
    }
    return render(request, "dashboard/budget/summary.html", context)
