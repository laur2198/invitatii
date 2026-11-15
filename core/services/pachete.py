"""Servicii: pachete — câte evenimente poate crea un user (limitele planurilor se aplică aici, S7)."""
from core.models import Invitatie, Purchase
from django.conf import settings as _dj_settings


# ---------------------------------------------------------------------------
# Event access / permission helpers
# ---------------------------------------------------------------------------

FREE_EVENTS_ALLOWED = getattr(_dj_settings, "FREE_EVENTS_ALLOWED", 1)  # câte evenimente gratuite are un user nou


def _get_user_event_allowance(user) -> int:
    """
    Returnează câte evenimente poate crea userul în total
    (gratuit + cumpărate). Suma max_events din toate Purchase-urile plătite
    plus FREE_EVENTS_ALLOWED dacă nu are niciun purchase.
    """
    paid = Purchase.objects.filter(user=user, status=Purchase.STATUS_PAID).select_related("plan")
    if not paid.exists():
        return FREE_EVENTS_ALLOWED
    return sum(p.plan.max_events for p in paid)


def _user_can_create_event(user) -> tuple[bool, str]:
    """
    Returnează (True, '') dacă userul poate crea un eveniment nou.
    Returnează (False, mesaj) dacă a atins limita.
    """
    current_count = Invitatie.objects.filter(owner=user).count()
    allowance = _get_user_event_allowance(user)
    if current_count < allowance:
        return True, ""
    if allowance == FREE_EVENTS_ALLOWED:
        return False, (
            f"Ai atins limita de {FREE_EVENTS_ALLOWED} eveniment(e) gratuit(e). "
            "Cumpără un pachet pentru a crea mai multe."
        )
    return False, (
        f"Ai atins limita de {allowance} eveniment(e) permise de pachetele tale. "
        "Cumpără un pachet suplimentar pentru mai multe."
    )
