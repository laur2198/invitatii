"""Servicii: bugetul (moneda afișată)."""
from core.models import Invitatie


def _resolve_currency_code(event: Invitatie, user) -> str:
    if event and getattr(event, "currency", None):
        return event.currency
    profile = getattr(user, "profile", None)
    if profile and getattr(profile, "currency", None):
        return profile.currency
    return Invitatie.CURRENCY_RON
