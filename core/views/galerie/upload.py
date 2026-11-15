"""Upload în galerie: organizator și invitați (cu sanitizarea numelui)."""
import json
import re

from django.contrib.auth.decorators import login_required
from django.core.serializers.json import DjangoJSONEncoder
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from core.models import GalleryAccessToken, GalleryMedia
from core.notificari import notifica_foto_noua
from core.services.acces import _resolve_invitation
from core.services.galerie import (
    GALLERY_ALLOWED_TYPES,
    GALLERY_ALLOWED_VIDEO_TYPES,
    GALLERY_MAX_FILE_SIZE,
    GALLERY_MAX_FILES_PER_REQUEST,
    GALLERY_MAX_MEDIA_PER_INVITATION,
    _compress_gallery_image,
    _serialize_gallery_media,
)
from core.services.galerie_acces import _gallery_session_key

# Permite doar caractere printabile Unicode; elimina null bytes si control chars
_SAFE_TEXT_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def _sanitize_uploader_name(value: str, max_length: int = 150) -> str:
    """Sterge caractere de control si taie la lungimea maxima."""
    from django.utils.html import strip_tags
    cleaned = strip_tags(value)           # elimina orice tag HTML
    cleaned = _SAFE_TEXT_RE.sub("", cleaned)  # elimina control chars
    return cleaned.strip()[:max_length]


@login_required
@require_POST
def galerie_publica_upload_api(request, slug_or_id: str):
    invitation = _resolve_invitation(slug_or_id)
    if not invitation:
        return JsonResponse({"error": "Invitatia nu a fost gasita"}, status=404)

    if not (request.user.is_staff or invitation.owner_id == request.user.id):
        return JsonResponse({"error": "Nu ai voie sa faci aceasta actiune"}, status=403)

    files = request.FILES.getlist("files") or request.FILES.getlist("file")
    if not files:
        return JsonResponse({"error": "Nu ai selectat fisiere."}, status=400)

    if len(files) > GALLERY_MAX_FILES_PER_REQUEST:
        return JsonResponse(
            {
                "error": f"Se pot incarca cel mult {GALLERY_MAX_FILES_PER_REQUEST} fisiere simultan."
            },
            status=400,
        )

    saved_items = []
    errors = []

    for uploaded in files:
        size = getattr(uploaded, "size", 0) or 0
        if size > GALLERY_MAX_FILE_SIZE:
            errors.append(
                f"{uploaded.name}: fisierul depaseste limita de {GALLERY_MAX_FILE_SIZE // (1024 * 1024)} MB."
            )
            continue

        content_type = (uploaded.content_type or "").lower()
        if content_type not in GALLERY_ALLOWED_TYPES:
            errors.append(
                f"{uploaded.name}: format neacceptat ({content_type or 'necunoscut'})."
            )
            continue

        media_type = (
            GalleryMedia.TYPE_VIDEO
            if content_type in GALLERY_ALLOWED_VIDEO_TYPES
            else GalleryMedia.TYPE_PHOTO
        )

        media = GalleryMedia.objects.create(
            invitation=invitation,
            owner=request.user,
            file=uploaded,
            original_name=(uploaded.name or "")[:255],
            media_type=media_type,
            caption="",
            size=size,
        )
        _compress_gallery_image(media)
        saved_items.append(_serialize_gallery_media(media, invitation))

    status_code = 200 if saved_items else 400
    response_payload = {"items": saved_items}
    if errors:
        response_payload["errors"] = errors

    if saved_items:
        uploader_name = request.user.get_full_name() or request.user.username
        notifica_foto_noua(invitation, uploader_name)

    return JsonResponse(
        response_payload,
        status=status_code,
        encoder=DjangoJSONEncoder,
    )


# ---------------------------------------------------------------------------
# 4.3 Upload invitat (cu token, fără login)
# ---------------------------------------------------------------------------

@require_POST
def galerie_publica_guest_upload_api(request, slug_or_id: str):
    """Invitatul uploadează fișiere folosind tokenul de acces din sesiune."""
    invitation = _resolve_invitation(slug_or_id)
    if not invitation:
        return JsonResponse({"error": "Invitatia nu a fost gasita"}, status=404)

    # Organizatorul sau staff → delegat la upload-ul existent (login required)
    if request.user.is_authenticated and (
        request.user.is_staff or invitation.owner_id == request.user.id
    ):
        return JsonResponse({"error": "Foloseste endpoint-ul de upload owner."}, status=400)

    # Verifică tokenul din sesiune sau body
    try:
        payload_json = json.loads(request.body.decode("utf-8") or "{}") if not request.FILES else {}
    except (json.JSONDecodeError, UnicodeDecodeError):
        payload_json = {}

    token = (
        request.session.get(_gallery_session_key(invitation.id), "")
        or (payload_json.get("token") or "").strip()
        or (request.POST.get("token") or "").strip()
    )

    token_obj = None
    if token:
        token_obj = GalleryAccessToken.objects.filter(
            invitation=invitation, token=token, status=GalleryAccessToken.STATUS_ALLOWED
        ).first()

    if not token_obj or not token_obj.allow_upload:
        return JsonResponse({"error": "Nu ai permisiunea să încarci fișiere."}, status=403)

    files = request.FILES.getlist("files") or request.FILES.getlist("file")
    if not files:
        return JsonResponse({"error": "Nu ai selectat fisiere."}, status=400)

    if len(files) > GALLERY_MAX_FILES_PER_REQUEST:
        return JsonResponse(
            {"error": f"Se pot incarca cel mult {GALLERY_MAX_FILES_PER_REQUEST} fisiere simultan."},
            status=400,
        )

    current_count = GalleryMedia.objects.filter(invitation=invitation).count()
    if current_count >= GALLERY_MAX_MEDIA_PER_INVITATION:
        return JsonResponse({"error": "Galeria a atins limita maximă de fișiere."}, status=400)

    guest_name = token_obj.guest_name or ""
    uploader_name_field = _sanitize_uploader_name(
        request.POST.get("uploader_name") or guest_name
    )
    auto_approve = invitation.gallery_auto_approve

    saved_items = []
    errors = []

    # Folosim owner-ul invitatiei pentru câmpul obligatoriu ForeignKey
    owner = invitation.owner

    for uploaded in files:
        size = getattr(uploaded, "size", 0) or 0
        if size > GALLERY_MAX_FILE_SIZE:
            errors.append(f"{uploaded.name}: fisierul depaseste limita de {GALLERY_MAX_FILE_SIZE // (1024 * 1024)} MB.")
            continue

        content_type = (uploaded.content_type or "").lower()
        if content_type not in GALLERY_ALLOWED_TYPES:
            errors.append(f"{uploaded.name}: format neacceptat ({content_type or 'necunoscut'}).")
            continue

        media_type = (
            GalleryMedia.TYPE_VIDEO
            if content_type in GALLERY_ALLOWED_VIDEO_TYPES
            else GalleryMedia.TYPE_PHOTO
        )

        media = GalleryMedia.objects.create(
            invitation=invitation,
            owner=owner,
            file=uploaded,
            original_name=(uploaded.name or "")[:255],
            media_type=media_type,
            caption=_sanitize_uploader_name((request.POST.get("caption") or ""), max_length=255),
            size=size,
            uploader_name=uploader_name_field,
            approved=auto_approve,
        )
        _compress_gallery_image(media)
        saved_items.append(_serialize_gallery_media(media, invitation))

    status_code = 200 if saved_items else 400
    response_payload = {"items": saved_items}
    if errors:
        response_payload["errors"] = errors

    if saved_items:
        notifica_foto_noua(invitation, uploader_name_field or "Invitat")

    return JsonResponse(
        response_payload,
        status=status_code,
        encoder=DjangoJSONEncoder,
    )
