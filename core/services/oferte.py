"""Servicii: ce se poate cumpăra pentru o invitație și cu cât — sursa unică pentru checkout, /preturi/,
pagina 402 a galeriei și emailul de după nuntă.

Reguli (decizie Laurențiu, 2026-11-16; CLAUDE.md → Prețuri):
- Primul pachet: prețul întreg.
- Upgrade: prețul țintă minus TOT ce s-a plătit pentru invitație (pachet + add-on); dacă suma plătită ≥ prețul
  țintă, upgrade-ul e gratuit.
- Add-on-ul Galerie se cumpără DOAR pe Esențial. Pe Complet galeria se oferă ca „Upgrade la Premium” (Complet +
  Galerie = 498 lei > Premium 449). Pe Gratuit galeria vine cu Premium.
"""
from dataclasses import dataclass
from decimal import Decimal

from django.db.models import Sum

from core.models import Plan, Purchase
from core.services import pachete


@dataclass(frozen=True)
class Oferta:
    plan: Plan
    tip: str          # Purchase.TIP_*
    pret: Decimal     # de plătit acum; 0 = gratuit

    @property
    def gratuita(self) -> bool:
        return self.pret <= 0

    @property
    def eticheta(self) -> str:
        pret = "gratuit" if self.gratuita else f"{self.pret:.0f} lei"
        if self.tip == Purchase.TIP_ADDON:
            return f"Adaugă galeria — {pret}"
        if self.tip == Purchase.TIP_UPGRADE:
            extra = ", include galeria" if self.plan.slug == Plan.SLUG_PREMIUM else ""
            return f"Upgrade la {self.plan.name} — {pret}{extra}"
        return f"Cumpără {self.plan.name} — {pret}"


class Refuz(Exception):
    """Planul nu se poate cumpăra pentru invitația asta (mesajul e pentru client)."""


def total_platit(invitatie) -> Decimal:
    platite = Purchase.objects.filter(invitation=invitatie, status=Purchase.STATUS_PAID)
    return platite.aggregate(n=Sum("amount"))["n"] or Decimal("0")


def _plan_curent(drepturi):
    return Plan.objects.filter(slug=drepturi.pachet).first()


def _oferta_addon(invitatie, plan, d) -> Oferta:
    if d.are(pachete.GALERIE):
        raise Refuz("Invitația are deja galeria inclusă.")
    if d.pachet == Plan.SLUG_COMPLET:
        premium = oferta(invitatie, Plan.objects.get(slug=Plan.SLUG_PREMIUM))
        raise Refuz(f"Pentru pachetul Complet, galeria vine cu upgrade-ul la Premium: {premium.eticheta}.")
    if d.pachet != Plan.SLUG_ESENTIAL:
        raise Refuz("Add-on-ul Galerie se adaugă la pachetul Esențial. Galeria e inclusă și în Premium.")
    return Oferta(plan=plan, tip=Purchase.TIP_ADDON, pret=plan.price)


def oferta(invitatie, plan) -> Oferta:
    """Oferta pentru `plan` pe `invitatie`, sau `Refuz` cu motivul."""
    if invitatie is None:
        raise Refuz("Alegeți invitația pentru care cumpărați pachetul.")
    d = pachete.drepturi(invitatie)
    if plan.slug == Plan.SLUG_GALERIE:
        return _oferta_addon(invitatie, plan, d)
    if plan.slug not in pachete.FUNCTII_PE_PACHET:
        raise Refuz("Pachetul selectat nu există.")
    curent = _plan_curent(d)
    if curent is None:  # gratuit: primul pachet, preț întreg
        return Oferta(plan=plan, tip=Purchase.TIP_PACHET, pret=max(Decimal("0"), plan.price - total_platit(invitatie)))
    if (curent.order, curent.price) >= (plan.order, plan.price):
        raise Refuz(f"Invitația are deja pachetul {curent.name}.")
    return Oferta(plan=plan, tip=Purchase.TIP_UPGRADE, pret=max(Decimal("0"), plan.price - total_platit(invitatie)))


def oferta_sau_motiv(invitatie, plan):
    """Pentru șabloane: Oferta sau textul refuzului."""
    try:
        return oferta(invitatie, plan)
    except Refuz as refuz:
        return str(refuz)


def oferta_galerie(invitatie):
    """Cum ajunge invitația la galerie: add-on (Esențial), upgrade la Premium (Gratuit, Complet), None dacă o are."""
    if invitatie is None or pachete.are_functie(invitatie, pachete.GALERIE):
        return None
    slug = Plan.SLUG_GALERIE if pachete.drepturi(invitatie).pachet == Plan.SLUG_ESENTIAL else Plan.SLUG_PREMIUM
    plan = Plan.objects.filter(slug=slug, is_active=True).first()
    if plan is None:
        return None
    try:
        return oferta(invitatie, plan)
    except Refuz:
        return None
