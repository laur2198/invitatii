from django.conf import settings
from django.core.exceptions import ValidationError
from django.urls import reverse

from core.services.acces import ACTIVE_INV_SESSION_KEY

from .models import EventCollaborator, Invitatie


def sidebar_invitations(request):
    """
    Injects the accessible events list + current user role into every template.
    Includes both owned events and accepted collaborations.
    """
    invitations = []
    active_id = ""
    current_user_role = None
    current_role_display = ""
    current_role_perms = set()

    user = getattr(request, "user", None)
    if user and user.is_authenticated:
        # ── All events the user can access (owner + accepted collaborator) ──
        collab_inv_ids = (
            EventCollaborator.objects.filter(user=user, accepted=True)
            .values_list("invitation_id", flat=True)
        )
        from django.db.models import Q
        qs = (
            Invitatie.objects.filter(Q(owner=user) | Q(id__in=collab_inv_ids))
            .only("id", "prenume_mireasa", "prenume_mire", "data_nunti", "created_at", "owner_id")
            .order_by("-created_at")
            .distinct()
        )

        edit_base = reverse("edit")
        for invitation in qs:
            invitations.append({
                "id": str(invitation.id),
                "label": str(invitation),
                "edit_url": f"{edit_base}?inv={invitation.id}",
                "is_owner": invitation.owner_id == user.id,
            })

        active_id = request.GET.get("inv") or request.POST.get("inv") or ""
        if not active_id:
            # Citeste din sesiune (setat de _get_selected_event)
            active_id = request.session.get(ACTIVE_INV_SESSION_KEY, "")
        if not active_id and invitations:
            active_id = invitations[0]["id"]

        # ── Determine current user role on the selected event ──
        if active_id:
            try:
                inv = Invitatie.objects.filter(id=active_id).first()
                if inv:
                    if inv.owner_id == user.id:
                        current_user_role = EventCollaborator.ROLE_OWNER
                    else:
                        collab = EventCollaborator.objects.filter(
                            invitation=inv, user=user, accepted=True
                        ).first()
                        if collab:
                            current_user_role = collab.role
                    if current_user_role:
                        current_role_display = dict(EventCollaborator.ROLE_CHOICES).get(
                            current_user_role, current_user_role
                        )
                        current_role_perms = EventCollaborator.ROLE_PERMISSIONS.get(
                            current_user_role, set()
                        )
            except (ValidationError, ValueError):  # ?inv= care nu e UUID
                pass

    return {
        "sidebar_invitations": invitations,
        "sidebar_active_invitation_id": active_id,
        "current_user_role": current_user_role,
        "current_role_display": current_role_display,
        "current_role_perms": current_role_perms,
    }


def global_settings(request):
    """Expune setări globale utile în toate template-urile."""
    wa = getattr(settings, 'SUPPORT_WHATSAPP_NUMBER', '')
    wa_link = f"https://wa.me/{wa.replace('+', '').replace(' ', '')}" if wa else ''
    return {
        "STRIPE_PUBLIC_KEY": getattr(settings, 'STRIPE_PUBLIC_KEY', ''),
        "TURNSTILE_SITE_KEY": getattr(settings, 'TURNSTILE_SITE_KEY', ''),
        "SITE_URL": getattr(settings, 'SITE_URL', ''),
        "SUPPORT_WHATSAPP_NUMBER": wa,
        "SUPPORT_WHATSAPP_LINK": wa_link,
        "DEBUG": settings.DEBUG,
    }


def features(request):
    """Feature flags în template-uri: {% if features.export_invitatie %}…{% endif %}."""
    from .features import toate
    return {"features": toate()}
