"""
Collaborator management views.
"""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from core.emails import send_collaborator_invite
from core.models import EventCollaborator, Invitatie

from ._base import (
    _get_accessible_events,
    _get_selected_event,
    user_has_perm,
)


@login_required
def colaboratori_viewer(request):
    current_invitation, accessible_events, inv_ok = _get_selected_event(request)
    if not inv_ok:
        raise Http404("Invitatia nu a fost gasita.")
    if not current_invitation:
        messages.info(request, "Creează mai întâi o invitație pentru a gestiona colaboratorii.")
        return redirect("creare_invitatie")
    if not user_has_perm(request.user, current_invitation, "manage_collaborators"):
        messages.error(request, "Nu ai permisiunea de a gestiona colaboratorii acestui eveniment.")
        return redirect("dashboard")

    collaborators = EventCollaborator.objects.filter(
        invitation=current_invitation
    ).select_related("user").order_by("accepted", "created_at")

    context = {
        "sidebar_active": "colaboratori",
        "sidebar_active_invitation_id": str(current_invitation.id),
        "current_invitation": current_invitation,
        "accessible_events": accessible_events,
        "collaborators": collaborators,
        "role_choices": EventCollaborator.ROLE_CHOICES,
        "inv_query": f"inv={current_invitation.id}",
        "can_manage": True,
    }
    return render(request, "utilizator/colaboratori.html", context)


@login_required
@require_POST
def colaborator_invita(request):
    inv_id = request.POST.get("inv", "").strip()
    current_invitation = None
    if inv_id:
        accessible = _get_accessible_events(request.user)
        current_invitation = accessible.filter(id=inv_id).first()
    if not current_invitation:
        messages.error(request, "Invitatia nu a fost gasita.")
        return redirect("colaboratori")
    if not user_has_perm(request.user, current_invitation, "manage_collaborators"):
        messages.error(request, "Nu ai permisiunea necesara.")
        return redirect(f"{reverse('colaboratori')}?inv={current_invitation.id}")

    email = request.POST.get("email", "").strip().lower()
    role = request.POST.get("role", EventCollaborator.ROLE_ORGANIZER)

    if not email:
        messages.error(request, "Adresa de email este obligatorie.")
        return redirect(f"{reverse('colaboratori')}?inv={current_invitation.id}")

    try:
        validate_email(email)
    except ValidationError:
        messages.error(request, "Adresa de email nu este validă.")
        return redirect(f"{reverse('colaboratori')}?inv={current_invitation.id}")

    valid_roles = [r for r, _ in EventCollaborator.ROLE_CHOICES if r != EventCollaborator.ROLE_OWNER]
    if role not in valid_roles:
        role = EventCollaborator.ROLE_ORGANIZER

    existing = EventCollaborator.objects.filter(
        invitation=current_invitation, email=email
    ).first()
    if existing:
        messages.warning(request, f"{email} a fost deja invitat la acest eveniment.")
        return redirect(f"{reverse('colaboratori')}?inv={current_invitation.id}")

    from django.contrib.auth import get_user_model
    User = get_user_model()
    invited_user = User.objects.filter(email__iexact=email).first()

    collab = EventCollaborator.objects.create(
        invitation=current_invitation,
        user=invited_user,
        email=email,
        role=role,
        invited_by=request.user,
        accepted=False,
    )

    accept_url = request.build_absolute_uri(
        reverse("colaborator_accepta", kwargs={"token": collab.token})
    )
    inviter_name = request.user.get_full_name() or request.user.username
    send_collaborator_invite(collab, accept_url, inviter_name)

    messages.success(request, f"Invitația a fost trimisă la {email}.")
    return redirect(f"{reverse('colaboratori')}?inv={current_invitation.id}")


@login_required
@require_POST
def colaborator_schimba_rol(request, collab_id: int):
    collab = get_object_or_404(EventCollaborator, id=collab_id)
    if not user_has_perm(request.user, collab.invitation, "manage_collaborators"):
        messages.error(request, "Nu ai permisiunea necesara.")
        return redirect(f"{reverse('colaboratori')}?inv={collab.invitation_id}")

    if collab.role == EventCollaborator.ROLE_OWNER:
        messages.error(request, "Rolul proprietarului nu poate fi schimbat.")
        return redirect(f"{reverse('colaboratori')}?inv={collab.invitation_id}")

    new_role = request.POST.get("role", "")
    valid_roles = [r for r, _ in EventCollaborator.ROLE_CHOICES if r != EventCollaborator.ROLE_OWNER]
    if new_role not in valid_roles:
        messages.error(request, "Rol invalid.")
        return redirect(f"{reverse('colaboratori')}?inv={collab.invitation_id}")

    collab.role = new_role
    collab.save(update_fields=["role"])
    messages.success(request, "Rolul a fost actualizat.")
    return redirect(f"{reverse('colaboratori')}?inv={collab.invitation_id}")


@login_required
@require_POST
def colaborator_sterge(request, collab_id: int):
    collab = get_object_or_404(EventCollaborator, id=collab_id)
    if not user_has_perm(request.user, collab.invitation, "manage_collaborators"):
        messages.error(request, "Nu ai permisiunea necesara.")
        return redirect(f"{reverse('colaboratori')}?inv={collab.invitation_id}")

    if collab.role == EventCollaborator.ROLE_OWNER:
        messages.error(request, "Proprietarul nu poate fi eliminat.")
        return redirect(f"{reverse('colaboratori')}?inv={collab.invitation_id}")

    inv_id = collab.invitation_id
    collab.delete()
    messages.success(request, "Colaboratorul a fost eliminat.")
    return redirect(f"{reverse('colaboratori')}?inv={inv_id}")


def colaborator_accepta(request, token: str):
    collab = get_object_or_404(EventCollaborator, token=token)

    if collab.accepted:
        messages.info(request, "Această invitație a fost deja acceptată.")
        if request.user.is_authenticated:
            return redirect(f"{reverse('colaboratori')}?inv={collab.invitation_id}")
        return redirect("login")

    if request.user.is_authenticated:
        collab.user = request.user
        collab.email = collab.email or request.user.email
        collab.accepted = True
        collab.accepted_at = timezone.now()
        collab.save(update_fields=["user", "email", "accepted", "accepted_at"])
        messages.success(
            request,
            f"Ai acceptat invitația la evenimentul \"{collab.invitation.titlu_eveniment or 'eveniment'}\" "
            f"cu rolul de {collab.get_role_display()}."
        )
        return redirect(f"{reverse('colaboratori')}?inv={collab.invitation_id}")

    request.session["pending_collab_token"] = token
    messages.info(request, "Autentifică-te sau creează un cont pentru a accepta invitația.")
    return redirect(f"{reverse('login')}?next={request.path}")
