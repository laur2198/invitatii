"""Servicii: galeria foto/video — media invitației, limite și tipuri acceptate, serializare, paginare."""
import logging

from django.conf import settings as _dj_settings
from django.core.paginator import Paginator
from django.db import transaction
from django.utils import timezone

from core.models import GalleryMedia, Invitatie

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Invitation media fields
# ---------------------------------------------------------------------------

INVITATION_MEDIA_FIELDS = [
    ("imagine_coperta", "Imagine coperta"),
    ("mireasa_poza", "Mireasa"),
    ("mire_poza", "Mire"),
    ("nas_poza", "Nas"),
    ("nasa_poza", "Nasa"),
    ("parinti_mireasa_mama_poza", "Mama mireasa"),
    ("parinti_mireasa_tata_poza", "Tata mireasa"),
    ("parinti_mire_mama_poza", "Mama mire"),
    ("parinti_mire_tata_poza", "Tata mire"),
    ("civila_poza_locatie", "Cununie civila"),
    ("religioasa_poza_locatie", "Cununie religioasa"),
    ("petrecere_poza_locatie", "Petrecere"),
]


def _gather_invitation_media(invitation):
    assets = []
    for field_name, display_label in INVITATION_MEDIA_FIELDS:
        image = getattr(invitation, field_name, None)
        if not image:
            continue
        assets.append(
            {
                "field": field_name,
                "label": display_label,
                "url": image.url,
            }
        )
    return assets


GALLERY_MEDIA_PAGE_SIZE = getattr(_dj_settings, "GALLERY_MEDIA_PAGE_SIZE", 16)


GALLERY_MAX_FILE_SIZE = getattr(_dj_settings, "GALLERY_MAX_FILE_SIZE", 25 * 1024 * 1024)


GALLERY_MAX_FILES_PER_REQUEST = getattr(_dj_settings, "GALLERY_MAX_FILES_PER_REQUEST", 10)


GALLERY_MAX_MEDIA_PER_INVITATION = getattr(_dj_settings, "GALLERY_MAX_MEDIA_PER_INVITATION", 10000)  # anti-abuz (B84)


GALLERY_ALLOWED_IMAGE_TYPES = {
    "image/jpeg",
    "image/png",
    "image/webp",
    "image/heic",
    "image/heif",
}


GALLERY_ALLOWED_VIDEO_TYPES = {
    "video/mp4",
    "video/quicktime",
}


GALLERY_ALLOWED_TYPES = GALLERY_ALLOWED_IMAGE_TYPES | GALLERY_ALLOWED_VIDEO_TYPES


GALLERY_ALLOWED_IMAGE_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
    ".heic",
    ".heif",
}


GALLERY_ALLOWED_VIDEO_EXTENSIONS = {
    ".mp4",
    ".mov",
    ".qt",
}


GALLERY_ALLOWED_EXTENSIONS = GALLERY_ALLOWED_IMAGE_EXTENSIONS | GALLERY_ALLOWED_VIDEO_EXTENSIONS


def sterge_media(media) -> None:
    """Șterge un fișier din galerie cu tot cu stocarea: originalul și varianta web (B95). Fișierele dispar după
    commit — dacă tranzacția pică, rândul rămâne și are încă fișierele. Eroarea de stocare e logată, nu ridicată."""
    fisiere = [(f.storage, f.name) for f in (media.file, media.fisier_web) if f]
    media.delete()

    def din_stocare():
        for stocare, nume in fisiere:
            stocare.delete(nume)
    transaction.on_commit(din_stocare, robust=True)


def _serialize_gallery_media(media: GalleryMedia, invitation: Invitatie):
    original = media.file.url if media.file else ""
    web = media.fisier_web.url if media.fisier_web else original  # galeria afișează varianta web (S8)
    is_host = media.owner_id == (invitation.owner_id or 0)
    uploader = media.uploader_name or (media.owner.get_full_name() if is_host else "") or ""
    return {
        "id": str(media.id),
        "album_id": str(invitation.id),
        "url_web": web,
        "url_retina": web,
        "url_original_private": original,  # descărcarea dă originalul
        "caption": media.caption or "",
        "tags": media.media_type or "",
        "likes_count": 0,
        "uploaded_by_role": "host" if is_host else "guest",
        "uploader_name": uploader,
        "status": "approved" if media.approved else "pending",
        "stare": media.stare,
        "created_at": media.created_at.isoformat(),
        "media_type": media.media_type,
        "width": media.width,
        "height": media.height,
        "duration": media.duration_seconds,
    }


def _serialize_fallback_asset(asset: dict, invitation: Invitatie, index: int):
    return {
        "id": f"asset-{index}-{asset['field']}",
        "album_id": str(invitation.id),
        "url_web": asset["url"],
        "url_retina": asset["url"],
        "url_original_private": asset["url"],
        "caption": asset["label"],
        "tags": asset["field"],
        "likes_count": 0,
        "uploaded_by_role": "host",
        "status": "approved",
        "created_at": invitation.created_at.isoformat()
        if invitation.created_at
        else timezone.now().isoformat(),
        "media_type": "photo",
        "width": None,
        "height": None,
        "duration": None,
    }


def _get_gallery_media_page(
    invitation: Invitatie,
    page: int,
    page_size: int = GALLERY_MEDIA_PAGE_SIZE,
    include_pending: bool = False,
):
    qs = GalleryMedia.objects.filter(invitation=invitation)
    if not include_pending:
        qs = qs.filter(approved=True)
    qs = qs.order_by("-created_at")
    total = qs.count()
    if total:
        paginator = Paginator(qs, page_size)
        page_obj = paginator.get_page(page)
        items = [_serialize_gallery_media(media, invitation) for media in page_obj.object_list]
        return items, page_obj.has_next(), paginator.count, True

    fallback = _gather_invitation_media(invitation)
    total_fallback = len(fallback)
    if not total_fallback:
        return [], False, 0, False
    start = (page - 1) * page_size
    end = start + page_size
    sliced = fallback[start:end]
    items = [
        _serialize_fallback_asset(asset, invitation, start + idx)
        for idx, asset in enumerate(sliced)
    ]
    has_next = end < total_fallback
    return items, has_next, total_fallback, False
