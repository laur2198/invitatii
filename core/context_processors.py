from django.conf import settings
from django.urls import reverse

from .models import Invitatie


def sidebar_invitations(request):
    """
    Add user's invitations to the template context so the sidebar
    can render a quick selector. Keeps the payload light and only runs
    for authenticated users.
    """
    invitations = []
    active_id = ""

    user = getattr(request, "user", None)
    if user and user.is_authenticated:
        qs = (
            Invitatie.objects.filter(owner=user)
            .only("id", "prenume_mireasa", "prenume_mire", "data_nunti", "created_at")
            .order_by("-created_at")
        )
        edit_base = reverse("edit")
        for invitation in qs:
            invitations.append(
                {
                    "id": str(invitation.id),
                    "label": str(invitation),
                    "edit_url": f"{edit_base}?inv={invitation.id}",
                }
            )
        active_id = request.GET.get("inv", "")

    return {
        "sidebar_invitations": invitations,
        "sidebar_active_invitation_id": active_id,
    }


def global_settings(request):
    """Expune setări globale utile în toate template-urile."""
    wa = getattr(settings, 'SUPPORT_WHATSAPP_NUMBER', '')
    wa_link = f"https://wa.me/{wa.replace('+', '').replace(' ', '')}" if wa else ''
    return {
        "STRIPE_PUBLIC_KEY": getattr(settings, 'STRIPE_PUBLIC_KEY', ''),
        "SITE_URL": getattr(settings, 'SITE_URL', ''),
        "SUPPORT_WHATSAPP_NUMBER": wa,
        "SUPPORT_WHATSAPP_LINK": wa_link,
        "DEBUG": settings.DEBUG,
    }
