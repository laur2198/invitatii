"""Servicii: galeria foto/video — media invitației, limite și tipuri acceptate, compresie, serializare, paginare."""
import io
import logging

from django.conf import settings as _dj_settings
from django.core.paginator import Paginator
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


GALLERY_MAX_MP = 2_000_000  # 2 megapixeli pentru galerie web


def _compress_gallery_image(media: "GalleryMedia") -> None:
    """Comprimă in-place o fotografie la max 2MP (JPEG 85%). Nu face nimic la video/erori."""
    if media.media_type != "photo":
        return
    try:
        from django.core.files.base import ContentFile
        from PIL import Image

        with media.file.open("rb") as f:
            img = Image.open(f)
            img.load()

        w, h = img.size
        if w * h <= GALLERY_MAX_MP:
            # Actualizăm doar dimensiunile dacă nu știm
            if not media.width or not media.height:
                media.width = w
                media.height = h
                media.save(update_fields=["width", "height"])
            return

        ratio = (GALLERY_MAX_MP / (w * h)) ** 0.5
        new_w, new_h = int(w * ratio), int(h * ratio)
        img = img.resize((new_w, new_h), Image.LANCZOS)

        if img.mode in ("RGBA", "P"):
            img = img.convert("RGB")

        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=85, optimize=True)
        new_size = buf.tell()
        buf.seek(0)

        original_name = media.file.name.split("/")[-1]
        # Forțăm extensia .jpg după compresie
        stem = original_name.rsplit(".", 1)[0]
        media.file.save(f"{stem}.jpg", ContentFile(buf.read()), save=False)
        media.size = new_size
        media.width = new_w
        media.height = new_h
        media.save(update_fields=["file", "size", "width", "height"])
    except Exception:  # PIL poate ridica multe tipuri; upload-ul merge și fără compresie
        logger.exception("Compresia imaginii a eșuat (media %s)", media.pk)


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
