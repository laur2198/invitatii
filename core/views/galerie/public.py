"""Galeria pentru invitați: pagina publică, accesul cu token, mesajul, lista de media."""
import json
from types import SimpleNamespace
from django.contrib.auth.decorators import login_required
from django.core.serializers.json import DjangoJSONEncoder
from django.http import JsonResponse
from django.shortcuts import render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST
from core.models import GalleryAccessToken
from core.services.rsvp import _parse_positive_int
from core.services.galerie import _get_gallery_media_page
from core.services.galerie_acces import (
    ACCESS_STATE_ALLOWED,
    ACCESS_STATE_INVALID,
    ACCESS_STATE_MISSING_TOKEN,
    ACCESS_STATE_NOT_PRESENT,
    ACCESS_STATE_RSVP_NO,
    _build_gallery_access_url,
    _gallery_session_key,
)
from core.services.acces import _resolve_invitation

from .upload import galerie_publica_upload_api


def galerie_publica_viewer(request, slug_or_id: str):
    invitatie = _resolve_invitation(slug_or_id)
    if not invitatie:
        return render(request, "404.html", status=404)

    preview_requested = (request.GET.get("preview") or "").lower() in {
        "1",
        "true",
        "da",
        "yes",
    }
    preview_mode = False
    if preview_requested and request.user.is_authenticated:
        if invitatie.owner_id == request.user.id or request.user.is_staff:
            preview_mode = True

    cover_url = ""
    if invitatie.imagine_coperta:
        cover_url = invitatie.imagine_coperta.url

    initial_items, initial_has_next, total_media, has_gallery_model = _get_gallery_media_page(
        invitatie, page=1
    )
    if not cover_url and initial_items:
        cover_url = initial_items[0]["url_web"]

    event_date_display = (
        invitatie.data_nunti.strftime("%d.%m.%Y") if invitatie.data_nunti else ""
    )
    location_label = invitatie.locatie_eveniment or invitatie.oras or ""
    slug_public = invitatie.link_personalizat or str(invitatie.id)
    visibility_code = "link" if invitatie.link_personalizat else "private"
    visibility_label = (
        "Privat - acces prin link" if visibility_code == "link" else "Privat"
    )
    guest_message = (
        invitatie.gallery_guest_message
        or invitatie.gand_miri
        or invitatie.intro_miri
        or ""
    )

    session_token = request.session.get(_gallery_session_key(invitatie.id), "")
    gallery_access_url = _build_gallery_access_url(request, invitatie, slug_public, session_token) if session_token else ""

    album_payload = {
        "id": str(invitatie.id),
        "slug_public": slug_public,
        "title": str(invitatie),
        "event_date": invitatie.data_nunti.isoformat() if invitatie.data_nunti else "",
        "event_date_display": event_date_display,
        "location": location_label,
        "cover_url": cover_url,
        "visibility": visibility_code,
        "visibility_label": visibility_label,
        "guest_message": guest_message,
        "guest_message_variant": "important" if guest_message else "default",
        "allow_guest_upload": False,
        "allow_message_edit": preview_mode,
        "can_edit_message": preview_mode,
        "media_count": total_media,
        "has_gallery_media": has_gallery_model,
    }

    message_endpoint = ""
    if preview_mode:
        message_endpoint = reverse(
            "galerie_publica_message_api", kwargs={"slug_or_id": slug_public}
        )
    access_endpoint = reverse(
        "galerie_publica_access_api", kwargs={"slug_or_id": slug_public}
    )
    media_endpoint = reverse(
        "galerie_publica_media_api", kwargs={"slug_or_id": slug_public}
    )
    upload_endpoint = ""
    if preview_mode and (request.user.is_staff or invitatie.owner_id == request.user.id):
        upload_endpoint = reverse(
            "galerie_publica_upload_api", kwargs={"slug_or_id": slug_public}
        )
    album_payload["allow_guest_upload"] = bool(upload_endpoint)

    guest_upload_endpoint = reverse(
        "galerie_publica_guest_upload", kwargs={"slug_or_id": slug_public}
    )
    guestbook_endpoint = reverse(
        "galerie_guestbook", kwargs={"slug_or_id": slug_public}
    )
    cerere_stergere_endpoint = reverse(
        "galerie_cerere_stergere", kwargs={"slug_or_id": slug_public}
    )
    album_payload["gallery_auto_approve"] = invitatie.gallery_auto_approve

    initial_page = 1 if initial_items else 0

    context = {
        "album": SimpleNamespace(**album_payload),
        "album_json": album_payload,
        "media_json": initial_items,
        "initial_page": initial_page,
        "initial_has_next": initial_has_next,
        "preview_mode": preview_mode,
        "message_endpoint": message_endpoint,
        "access_endpoint": access_endpoint,
        "gallery_access_url": gallery_access_url,
        "media_endpoint": media_endpoint,
        "upload_endpoint": upload_endpoint,
        "guest_upload_endpoint": guest_upload_endpoint,
        "guestbook_endpoint": guestbook_endpoint,
        "cerere_stergere_endpoint": cerere_stergere_endpoint,
    }
    return render(request, "public/gallery_public.html", context)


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
