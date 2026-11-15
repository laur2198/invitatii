"""Sumarul bugetului (cu categoriile implicite la prima deschidere)."""
from decimal import Decimal
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import DecimalField, ExpressionWrapper, Sum
from django.db.models.functions import Coalesce
from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods
from core.forms import BudgetCurrencyForm
from core.models import BudgetCategory, BudgetItem, Invitatie, Raspunsuri
from core.services.acces import _get_selected_event, user_has_perm
from core.services.buget import _resolve_currency_code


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
            invitatie = currency_form.save(commit=False)
            invitatie.save(update_fields=["currency"])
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
