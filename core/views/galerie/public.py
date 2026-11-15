"""Galeria pentru invitați: pagina publică, accesul cu token, mesajul, lista de media."""
import json

from django.contrib.auth.decorators import login_required
from django.core.serializers.json import DjangoJSONEncoder
from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from core.models import GalleryAccessToken
from core.services.acces import _resolve_invitation
from core.services.galerie import _get_gallery_media_page
from core.services.galerie_acces import (
    ACCESS_STATE_ALLOWED,
    ACCESS_STATE_INVALID,
    ACCESS_STATE_MISSING_TOKEN,
    ACCESS_STATE_NOT_PRESENT,
    ACCESS_STATE_RSVP_NO,
)
from core.services.galerie_publica import context_galerie_publica
from core.services.rsvp import _parse_positive_int


def galerie_publica_viewer(request, slug_or_id: str):
    invitatie = _resolve_invitation(slug_or_id)
    if not invitatie:
        return render(request, "404.html", status=404)
    return render(request, "public/gallery_public.html", context_galerie_publica(request, invitatie))


@login_required
@require_POST
def galerie_publica_message_api(request, slug_or_id: str):
    invitation = _resolve_invitation(slug_or_id)
    if not invitation:
        return JsonResponse({"error": "Invitatia nu a fost gasita"}, status=404)

    if not (request.user.is_staff or invitation.owner_id == request.user.id):
        return JsonResponse({"error": "Nu ai voie sa faci aceasta actiune"}, status=403)

    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"error": "Payload JSON invalid"}, status=400)

    message = (payload.get("message") or "").strip()
    if not message:
        return JsonResponse({"error": "Mesajul nu poate fi gol"}, status=400)
    if len(message) > 280:
        return JsonResponse({"error": "Mesajul poate avea maximum 280 caractere"}, status=400)

    invitation.gallery_guest_message = message
    invitation.save(update_fields=["gallery_guest_message"])

    return JsonResponse({"ok": True, "message": message})


@require_POST
def galerie_publica_access_api(request, slug_or_id: str):
    invitation = _resolve_invitation(slug_or_id)
    if not invitation:
        return JsonResponse({"error": "Invitatia nu a fost gasita"}, status=404)

    # Organizatorul sau staff-ul au acces direct (inclusiv in preview)
    if request.user.is_authenticated and (
        request.user.is_staff or invitation.owner_id == request.user.id
    ):
        return JsonResponse(
            {
                "status": ACCESS_STATE_ALLOWED,
                "guest_name": "",
                "can_upload": True,
            }
        )

    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        payload = {}

    token = (payload.get("token") or "").strip()
    if not token:
        return JsonResponse(
            {
                "status": ACCESS_STATE_MISSING_TOKEN,
                "guest_name": "",
                "can_upload": False,
            }
        )

    token_obj = GalleryAccessToken.objects.filter(
        invitation=invitation, token=token
    ).first()

    if not token_obj:
        return JsonResponse(
            {
                "status": ACCESS_STATE_INVALID,
                "guest_name": "",
                "can_upload": False,
            }
        )

    if token_obj.status == GalleryAccessToken.STATUS_REVOKED:
        return JsonResponse(
            {
                "status": ACCESS_STATE_INVALID,
                "guest_name": token_obj.guest_name or "",
                "can_upload": False,
            }
        )

    if token_obj.status == GalleryAccessToken.STATUS_ALLOWED:
        now = timezone.now()
        token_obj.last_used_at = now
        token_obj.save(update_fields=["last_used_at"])
        return JsonResponse(
            {
                "status": ACCESS_STATE_ALLOWED,
                "guest_name": token_obj.guest_name or "",
                "can_upload": bool(token_obj.allow_upload),
            }
        )

    if token_obj.status == GalleryAccessToken.STATUS_RSVP_NO:
        return JsonResponse(
            {
                "status": ACCESS_STATE_RSVP_NO,
                "guest_name": token_obj.guest_name or "",
                "can_upload": False,
            }
        )

    if token_obj.status == GalleryAccessToken.STATUS_NOT_PRESENT:
        return JsonResponse(
            {
                "status": ACCESS_STATE_NOT_PRESENT,
                "guest_name": token_obj.guest_name or "",
                "can_upload": False,
            }
        )

    return JsonResponse(
        {
            "status": ACCESS_STATE_INVALID,
            "guest_name": token_obj.guest_name or "",
            "can_upload": False,
        }
    )


@require_GET
def galerie_publica_media_api(request, slug_or_id: str):
    invitation = _resolve_invitation(slug_or_id)
    if not invitation:
        return JsonResponse({"error": "Invitatia nu a fost gasita"}, status=404)

    # Daca invitatia are parola, verifica sesiunea de acces (setata in invitatie_publica_by_slug)
    if invitation.access_password:
        is_owner = request.user.is_authenticated and (
            invitation.owner_id == request.user.id or request.user.is_staff
        )
        if not is_owner:
            pw_session_key = f"inv_access_{invitation.id}"
            if not request.session.get(pw_session_key, False):
                return JsonResponse({"error": "Acces restrictionat"}, status=403)

    page = _parse_positive_int(request.GET.get("page"), default=1, minimum=1)
    items, has_next, total, _ = _get_gallery_media_page(invitation, page)

    return JsonResponse(
        {
            "items": items,
            "page": page,
            "has_next": has_next,
            "total": total,
        },
        encoder=DjangoJSONEncoder,
    )
