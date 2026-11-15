"""Servicii: accesul la invitații — ce invitații vede un user, rolul și permisiunile lui, invitația selectată."""
from uuid import UUID
from django.db.models import Q
from django.core.exceptions import ValidationError
from core.models import EventCollaborator, Invitatie
from core.services.parametri import uuid_valid


def _get_accessible_events(user):
    """Returnează toate evenimentele la care userul are acces (owner sau colaborator acceptat)."""
    if not user or not user.is_authenticated:
        return Invitatie.objects.none()
    collab_inv_ids = (
        EventCollaborator.objects.filter(user=user, accepted=True)
        .values_list("invitation_id", flat=True)
    )
    return (
        Invitatie.objects.filter(
            Q(owner=user) | Q(id__in=collab_inv_ids)
        )
        .distinct()
        .order_by("-created_at")
    )


def get_user_role(user, event: Invitatie) -> str | None:
    """
    Returnează rolul userului pe eveniment sau None dacă nu are acces.
    Owner-ul are rolul ROLE_OWNER indiferent dacă există înregistrare în EventCollaborator.
    """
    if not user or not user.is_authenticated or not event:
        return None
    if event.owner_id == user.id:
        return EventCollaborator.ROLE_OWNER
    collab = EventCollaborator.objects.filter(
        invitation=event, user=user, accepted=True
    ).first()
    return collab.role if collab else None


def user_can_access_event(user, event: Invitatie) -> bool:
    return get_user_role(user, event) is not None


def user_has_perm(user, event: Invitatie, perm: str) -> bool:
    """Verifică dacă userul are o permisiune specifică pe eveniment."""
    role = get_user_role(user, event)
    if not role:
        return False
    return perm in EventCollaborator.ROLE_PERMISSIONS.get(role, set())


ACTIVE_INV_SESSION_KEY = "active_inv_id"


def _get_selected_event(request):
    """
    Returneaza invitația selectata de user, cu persistenta in sesiune.

    Prioritate:
      1. ?inv= / POST inv din request curent  →  salveaza in sesiune
      2. Valoarea din sesiune (navigare anterioara)
      3. Prima invitatie accesibila (fallback)
    """
    accessible_events = _get_accessible_events(request.user)
    requested_inv = (request.GET.get("inv") or request.POST.get("inv") or "").strip()

    if requested_inv:
        # Un ?inv= care nu e UUID = invitație inexistentă (altfel ValidationError → 500).
        inv_id = uuid_valid(requested_inv)
        selected = accessible_events.filter(id=inv_id).first() if inv_id else None
        if selected:
            request.session[ACTIVE_INV_SESSION_KEY] = str(selected.id)
            return selected, accessible_events, True
        return None, accessible_events, False

    # Incearca sesiunea
    session_inv_id = uuid_valid(request.session.get(ACTIVE_INV_SESSION_KEY, ""))
    if session_inv_id:
        selected = accessible_events.filter(id=session_inv_id).first()
        if selected:
            return selected, accessible_events, True

    # Fallback la prima invitatie, si o salveaza in sesiune
    first = accessible_events.first()
    if first:
        request.session[ACTIVE_INV_SESSION_KEY] = str(first.id)
    return first, accessible_events, bool(first)


def _resolve_invitation(slug_or_id: str):
    invitation = Invitatie.objects.filter(link_personalizat=slug_or_id).first()
    if invitation:
        return invitation
    try:
        _ = UUID(slug_or_id)
        return Invitatie.objects.get(id=slug_or_id)
    except (ValueError, Invitatie.DoesNotExist):
        return None
