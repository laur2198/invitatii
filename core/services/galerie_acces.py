"""Servicii: accesul invitaților la galerie — token-uri, starea accesului, sesiune, link de acces."""
import secrets

from django.urls import reverse

from core.models import GalleryAccessToken, Invitatie, Raspunsuri

ACCESS_STATE_ALLOWED = "ALLOWED"


ACCESS_STATE_MISSING_TOKEN = "MISSING_TOKEN"  # noqa: S105 — stare de acces, nu parolă


ACCESS_STATE_INVALID = "INVALID"


ACCESS_STATE_RSVP_NO = GalleryAccessToken.STATUS_RSVP_NO


ACCESS_STATE_NOT_PRESENT = GalleryAccessToken.STATUS_NOT_PRESENT


ACCESS_STATE_REVOKED = GalleryAccessToken.STATUS_REVOKED


GALLERY_SESSION_PREFIX = "gallery_token_"


def _gallery_session_key(invitation_id):
    return f"{GALLERY_SESSION_PREFIX}{invitation_id}"


def _guest_display_name(nume: str, prenume: str) -> str:
    parts = [part.strip() for part in [nume or "", prenume or ""] if part and part.strip()]
    return " ".join(parts)


def _generate_gallery_token() -> str:
    return secrets.token_urlsafe(16)


def _find_token_by_guest(invitation: Invitatie, nume: str, prenume: str):
    guest_name = _guest_display_name(nume, prenume)
    if not guest_name:
        return None
    return (
        GalleryAccessToken.objects.filter(
            invitation=invitation, guest_name__iexact=guest_name
        )
        .order_by("-updated_at")
        .first()
    )


def _ensure_gallery_token(invitation: Invitatie, response: Raspunsuri, *, allow_upload=False):
    guest_name = _guest_display_name(response.nume, response.prenume)
    token_obj = response.gallery_access_token
    if token_obj:
        token_obj.status = GalleryAccessToken.STATUS_ALLOWED
        token_obj.allow_upload = allow_upload
        if guest_name:
            token_obj.guest_name = guest_name
        token_obj.save(update_fields=["status", "allow_upload", "guest_name", "updated_at"])
        return token_obj

    existing = _find_token_by_guest(invitation, response.nume, response.prenume)
    if existing:
        existing.status = GalleryAccessToken.STATUS_ALLOWED
        existing.allow_upload = allow_upload
        if guest_name:
            existing.guest_name = guest_name
        existing.save(update_fields=["status", "allow_upload", "guest_name", "updated_at"])
        response.gallery_access_token = existing
        response.save(update_fields=["gallery_access_token"])
        return existing

    token_obj = GalleryAccessToken.objects.create(
        invitation=invitation,
        token=_generate_gallery_token(),
        guest_name=guest_name,
        status=GalleryAccessToken.STATUS_ALLOWED,
        allow_upload=allow_upload,
    )
    response.gallery_access_token = token_obj
    response.save(update_fields=["gallery_access_token"])
    return token_obj


def _mark_token_status(invitation: Invitatie, response: Raspunsuri, status: str):
    token_obj = response.gallery_access_token
    if not token_obj:
        token_obj = _find_token_by_guest(invitation, response.nume, response.prenume)
        if token_obj:
            response.gallery_access_token = token_obj
            response.save(update_fields=["gallery_access_token"])
    if token_obj:
        token_obj.status = status
        token_obj.allow_upload = False
        token_obj.save(update_fields=["status", "allow_upload", "updated_at"])
    return token_obj


def _build_gallery_access_url(request, invitation: Invitatie, slug_public: str, token: str) -> str:
    base_url = reverse("galerie_publica", kwargs={"slug_or_id": slug_public})
    if not token:
        return ""
    absolute = request.build_absolute_uri(base_url)
    separator = "&" if "?" in absolute else "?"
    return f"{absolute}{separator}token={token}"
