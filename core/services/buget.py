"""Servicii: bugetul — moneda afișată, categoriile implicite, sumarul (totaluri, grafice)."""
import json
from decimal import Decimal

from django.db.models import DecimalField, ExpressionWrapper, Sum
from django.db.models.functions import Coalesce

from core.models import BudgetCategory, BudgetItem, Invitatie, Raspunsuri

ZERO = Decimal("0.00")

# Notă (B43): denumirile sunt în engleză — de tradus (schimbare de comportament, separat).
CATEGORII_IMPLICITE = [
    "Reception", "Apparel", "Photography", "Decorations", "Transportation",
    "Gifts", "Music", "Flowers", "Stationery / Printing", "Other Expenses",
]

CULORI_DONUT = [
    "#172a1e", "#566342", "#7a8f5e", "#a3b87d", "#c9d9a0",
    "#2d4033", "#3d5545", "#8a9e6e", "#b5c990", "#d9e8b5",
]


def _resolve_currency_code(event: Invitatie, user) -> str:
    if event and getattr(event, "currency", None):
        return event.currency
    profile = getattr(user, "profile", None)
    if profile and getattr(profile, "currency", None):
        return profile.currency
    return Invitatie.CURRENCY_RON


def seed_categorii_implicite(invitatie: Invitatie) -> None:
    """La prima deschidere a bugetului: cele 10 categorii implicite."""
    if BudgetCategory.objects.filter(event=invitatie).exists():
        return
    BudgetCategory.objects.bulk_create([
        BudgetCategory(event=invitatie, name=nume, order=index + 1)
        for index, nume in enumerate(CATEGORII_IMPLICITE)
    ])


def categorii_cu_sume(invitatie: Invitatie, cu_diferenta: bool = True):
    """Categoriile, ordonate, cu sumele estimate/cheltuite (și diferența)."""
    estimat = Coalesce(Sum("items__estimated_amount"), ZERO)
    cheltuit = Coalesce(Sum("items__actual_amount"), ZERO)
    anotari = {"estimated_sum": estimat, "actual_sum": cheltuit}
    if cu_diferenta:
        anotari["over_under_sum"] = ExpressionWrapper(
            Coalesce(Sum("items__estimated_amount"), ZERO)
            - Coalesce(Sum("items__actual_amount"), ZERO),
            output_field=DecimalField(max_digits=10, decimal_places=2),
        )
    return BudgetCategory.objects.filter(event=invitatie).order_by("order", "name").annotate(**anotari)


def totaluri(invitatie: Invitatie) -> dict:
    return BudgetItem.objects.filter(category__event=invitatie).aggregate(
        estimated=Coalesce(Sum("estimated_amount"), ZERO),
        actual=Coalesce(Sum("actual_amount"), ZERO),
    )


def _invitati_confirmati(invitatie: Invitatie) -> int:
    return Raspunsuri.objects.filter(invitatie=invitatie, confirmare=True).aggregate(
        total=Coalesce(Sum("numar_persoane"), 0)
    )["total"] or 0


def _grafic(categorii) -> tuple:
    """Rândurile graficului de bare (procente din maximul categoriilor)."""
    maxim = ZERO
    randuri = []
    for categorie in categorii:
        maxim = max(maxim, categorie.estimated_sum, categorie.actual_sum)
        randuri.append({"name": categorie.name, "estimated": categorie.estimated_sum,
                        "actual": categorie.actual_sum, "estimated_pct": ZERO, "actual_pct": ZERO})
    if maxim == 0:
        maxim = Decimal("1.00")
    for rand in randuri:
        rand["estimated_pct"] = (rand["estimated"] / maxim) * 100
        rand["actual_pct"] = (rand["actual"] / maxim) * 100
    return randuri, maxim


def _donut_json(categorii) -> str:
    cu_cheltuieli = [c for c in categorii if c.actual_sum > 0]
    return json.dumps({
        "labels": [c.name for c in cu_cheltuieli],
        "data": [float(c.actual_sum) for c in cu_cheltuieli],
        "colors": CULORI_DONUT[:len(cu_cheltuieli)],
    })


def sumar_buget(invitatie: Invitatie) -> dict:
    """Datele paginii de sumar: categorii, totaluri, widget-uri, grafice."""
    categorii = categorii_cu_sume(invitatie)
    total = totaluri(invitatie)
    estimat, cheltuit = total["estimated"], total["actual"]
    confirmati = _invitati_confirmati(invitatie)
    randuri, maxim = _grafic(categorii)
    return {
        "categories": categorii,
        "overall": {"estimated": estimat, "actual": cheltuit, "over_under": estimat - cheltuit},
        "widgets": {
            "progress_pct": (cheltuit / estimat) * 100 if estimat > 0 else ZERO,
            "rsvp_yes": confirmati,
            "cost_per_guest": (cheltuit / Decimal(confirmati)) if confirmati else ZERO,
        },
        "chart_rows": randuri,
        "chart_max": maxim,
        "donut_json": _donut_json(categorii),
    }
