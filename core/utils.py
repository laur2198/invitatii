"""
core/utils.py — Utilitare împărtășite între module

Funcții helper folosite de mai mulți controlleri (finance, gallery, guests, events).
"""
from uuid import UUID

from django.core.exceptions import FieldDoesNotExist

from core.models import Invitatie


# ---------------------------------------------------------------------------
# Permission helpers
# ---------------------------------------------------------------------------

def _model_has_field(model, field_name: str) -> bool:
    try:
        model._meta.get_field(field_name)
        return True
    except FieldDoesNotExist:
        return False


def _get_accessible_events(user):
    """Returnează toate invitațiile la care utilizatorul are acces (owner sau colaborator)."""
    if not user or not user.is_authenticated:
        return Invitatie.objects.none()
    qs = Invitatie.objects.filter(owner=user)
    collaborator_fields = [
        "co_owner", "co_owners", "collaborator", "collaborators",
        "partner", "partners", "members", "event_members", "invitation_members",
    ]
    for field_name in collaborator_fields:
        if not _model_has_field(Invitatie, field_name):
            continue
        qs = qs | Invitatie.objects.filter(**{field_name: user})
    return qs.distinct().order_by("-created_at")


def user_can_access_event(user, event: Invitatie) -> bool:
    """Verifică dacă utilizatorul poate accesa o invitație (owner sau colaborator)."""
    if not user or not user.is_authenticated or not event:
        return False
    if event.owner_id == user.id:
        return True
    collaborator_fields = [
        "co_owner", "co_owners", "collaborator", "collaborators",
        "partner", "partners", "members", "event_members", "invitation_members",
    ]
    for field_name in collaborator_fields:
        if not _model_has_field(Invitatie, field_name):
            continue
        try:
            related = getattr(event, field_name)
        except AttributeError:
            continue
        if hasattr(related, "filter") and related.filter(pk=user.pk).exists():
            return True
        if getattr(related, "id", None) == user.id:
            return True
    return False


def _get_selected_event(request):
    """Returnează invitația selectată din request (GET/POST ?inv=) sau prima disponibilă."""
    accessible_events = _get_accessible_events(request.user)
    requested_inv = (request.GET.get("inv") or request.POST.get("inv") or "").strip()
    if requested_inv:
        selected = accessible_events.filter(id=requested_inv).first()
        if selected:
            return selected, accessible_events, True
        return None, accessible_events, False
    return accessible_events.first(), accessible_events, True


def _resolve_currency_code(event: Invitatie, user) -> str:
    """Returnează codul monedei: din invitație, din profil, sau RON implicit."""
    if event and getattr(event, "currency", None):
        return event.currency
    profile = getattr(user, "profile", None)
    if profile and getattr(profile, "currency", None):
        return profile.currency
    return Invitatie.CURRENCY_RON


def _resolve_invitation(slug_or_id: str):
    """Caută o invitație după slug personalizat sau UUID."""
    invitation = Invitatie.objects.filter(link_personalizat=slug_or_id).first()
    if invitation:
        return invitation
    try:
        _ = UUID(slug_or_id)
        return Invitatie.objects.get(id=slug_or_id)
    except (ValueError, Invitatie.DoesNotExist):
        return None
