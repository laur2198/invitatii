"""
Shared helpers, constants, and permission utilities used across all view modules.
"""
import csv
import io
import json
import secrets
from decimal import Decimal
from datetime import date, timedelta
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.mail import mail_admins, send_mail
from django.core.paginator import Paginator
from django.core.serializers.json import DjangoJSONEncoder
from django.core.validators import validate_email
from django.db.models import (
    Case,
    Count,
    DecimalField,
    ExpressionWrapper,
    F,
    IntegerField,
    Q,
    Max,
    Sum,
    When,
)
from django.db.models.functions import Coalesce
from django.http import Http404, HttpResponse, JsonResponse
from django.middleware.csrf import get_token
from django.shortcuts import get_object_or_404, redirect, render
from django.templatetags.static import static
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.utils.timezone import localtime
from django.views.decorators.http import require_GET, require_http_methods, require_POST
from django.views.generic import CreateView, DeleteView, ListView, UpdateView
from django.core.exceptions import FieldDoesNotExist, ValidationError

from core.emails import send_collaborator_invite  # ramane email — destinatar extern
from core.services.parametri import uuid_valid
from core.notificari import (
    notifica_bun_venit,
    notifica_foto_noua,
    notifica_rsvp_nou,
)
from core.forms import (
    AccountPasswordChangeForm,
    BudgetCategoryForm,
    BudgetCurrencyForm,
    BudgetItemForm,
    InvitatieForm,
    ProfileInfoForm,
    SignupForm,
)
from core.models import (
    BudgetCategory,
    BudgetItem,
    CerereStergere,
    ContactRequest,
    EventCollaborator,
    GalleryAccessToken,
    GalleryMedia,
    GuestbookMessage,
    Invitatie,
    Plan,
    Purchase,
    Profile,
    Raspunsuri,
    SeatingPlan,
    SupportArticle,
    SupportCategory,
    Templates,
)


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


# ---------------------------------------------------------------------------
# Gallery constants — valori preluate din settings (cu fallback pentru siguranta)
# ---------------------------------------------------------------------------
from django.conf import settings as _dj_settings

GALLERY_MEDIA_PAGE_SIZE = getattr(_dj_settings, "GALLERY_MEDIA_PAGE_SIZE", 16)
GALLERY_MAX_FILE_SIZE = getattr(_dj_settings, "GALLERY_MAX_FILE_SIZE", 25 * 1024 * 1024)
GALLERY_MAX_FILES_PER_REQUEST = getattr(_dj_settings, "GALLERY_MAX_FILES_PER_REQUEST", 10)
GALLERY_MAX_MEDIA_PER_INVITATION = getattr(_dj_settings, "GALLERY_MAX_MEDIA_PER_INVITATION", 500)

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

ACCESS_STATE_ALLOWED = "ALLOWED"
ACCESS_STATE_MISSING_TOKEN = "MISSING_TOKEN"
ACCESS_STATE_INVALID = "INVALID"
ACCESS_STATE_RSVP_NO = GalleryAccessToken.STATUS_RSVP_NO
ACCESS_STATE_NOT_PRESENT = GalleryAccessToken.STATUS_NOT_PRESENT
ACCESS_STATE_REVOKED = GalleryAccessToken.STATUS_REVOKED

GALLERY_SESSION_PREFIX = "gallery_token_"


def _compress_gallery_image(media: "GalleryMedia") -> None:
    """Comprimă in-place o fotografie la max 2MP (JPEG 85%). Nu face nimic la video/erori."""
    if media.media_type != "photo":
        return
    try:
        from PIL import Image
        from django.core.files.base import ContentFile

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
    except Exception:
        pass  # Nu blocăm upload-ul dacă compresia eșuează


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


def _resolve_invitation(slug_or_id: str):
    invitation = Invitatie.objects.filter(link_personalizat=slug_or_id).first()
    if invitation:
        return invitation
    try:
        _ = UUID(slug_or_id)
        return Invitatie.objects.get(id=slug_or_id)
    except (ValueError, Invitatie.DoesNotExist):
        return None


def _serialize_gallery_media(media: GalleryMedia, invitation: Invitatie):
    base_url = media.file.url if media.file else ""
    is_host = media.owner_id == (invitation.owner_id or 0)
    uploader = media.uploader_name or (media.owner.get_full_name() if is_host else "") or ""
    return {
        "id": str(media.id),
        "album_id": str(invitation.id),
        "url_web": base_url,
        "url_retina": base_url,
        "url_original_private": base_url,
        "caption": media.caption or "",
        "tags": media.media_type or "",
        "likes_count": 0,
        "uploaded_by_role": "host" if is_host else "guest",
        "uploader_name": uploader,
        "status": "approved" if media.approved else "pending",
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


# ---------------------------------------------------------------------------
# Seating helpers
# ---------------------------------------------------------------------------

def _compute_seating_summary(plan_data):
    plan_data = plan_data or {}
    tables = plan_data.get("tables") or []
    unassigned = plan_data.get("unassigned") or []
    total_capacity = sum(max(0, int(table.get("capacity") or 0)) for table in tables)
    assigned = sum(
        max(0, int(guest.get("count") or 0))
        for table in tables
        for guest in table.get("guests", [])
    )
    total_confirmed = assigned + sum(max(0, int(guest.get("count") or 0)) for guest in unassigned)
    effective_capacity = max(total_capacity, total_confirmed)
    free = max(effective_capacity - assigned, 0)
    return {
        "tables": len(tables),
        "total_capacity": effective_capacity,
        "occupied": assigned,
        "free": free,
        "confirmed": total_confirmed,
    }


# ---------------------------------------------------------------------------
# Parse helpers
# ---------------------------------------------------------------------------

def _parse_confirmare(value, default=None):
    if isinstance(value, bool):
        return value
    if value is None:
        return default
    normalized = str(value).strip().lower()
    if not normalized:
        return default
    truthy = {"da", "true", "1", "on", "y", "yes"}
    falsy = {"nu", "false", "0", "off", "n", "no"}
    if normalized in truthy:
        return True
    if normalized in falsy:
        return False
    return default


def _parse_positive_int(value, default=1, minimum=1, *, strict=False):
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return default
    if parsed < minimum:
        return default if strict else minimum
    return parsed


# ---------------------------------------------------------------------------
# RSVP helper
# ---------------------------------------------------------------------------

def _process_rsvp_submission(request, invitatie, redirect_name, redirect_kwargs=None):
    if request.method != "POST":
        return None
    raspuns_raw = (request.POST.get("raspuns") or "").strip().lower()
    valid_raspunsuri = {Raspunsuri.RASPUNS_DA, Raspunsuri.RASPUNS_NU, Raspunsuri.RASPUNS_POATE}
    # Backward-compat: accept old "confirmare" bool field too
    if raspuns_raw not in valid_raspunsuri:
        legacy = _parse_confirmare(request.POST.get("confirmare"))
        if legacy is True:
            raspuns_raw = Raspunsuri.RASPUNS_DA
        elif legacy is False:
            raspuns_raw = Raspunsuri.RASPUNS_NU
        else:
            raspuns_raw = None

    confirmare = raspuns_raw == Raspunsuri.RASPUNS_DA

    nume    = (request.POST.get("nume")    or "").strip()
    prenume = (request.POST.get("prenume") or "").strip()
    email   = (request.POST.get("email")   or "").strip()
    nr_raw  = (request.POST.get("numar_persoane") or "1").strip()
    mesaj   = (request.POST.get("mesaj")   or "").strip()
    meniu   = (request.POST.get("meniu")   or "").strip()
    alergii = (request.POST.get("alergii") or "").strip()

    errors = []
    if raspuns_raw is None:
        errors.append("Alege dacă poți veni.")
    if not prenume:
        errors.append("Completează prenumele.")
    if not nume:
        errors.append("Completează numele.")

    numar_persoane = _parse_positive_int(nr_raw, default=1)

    if errors:
        for error in errors:
            messages.error(request, error)
        return None

    response = Raspunsuri.objects.create(
        invitatie=invitatie,
        confirmare=confirmare,
        raspuns=raspuns_raw,
        nume=nume,
        prenume=prenume,
        email=email,
        numar_persoane=numar_persoane,
        meniu=meniu,
        alergii=alergii,
        mesaj=mesaj,
    )
    session_key = _gallery_session_key(invitatie.id)
    if confirmare:
        token_obj = _ensure_gallery_token(invitatie, response, allow_upload=False)
        if token_obj:
            request.session[session_key] = token_obj.token
            request.session.modified = True
    else:
        token_obj = _mark_token_status(invitatie, response, GalleryAccessToken.STATUS_RSVP_NO)
        session_token = request.session.get(session_key)
        if session_token and (not token_obj or token_obj.token != session_token):
            other = GalleryAccessToken.objects.filter(
                invitation=invitatie,
                token=session_token,
            ).first()
            if other:
                other.status = GalleryAccessToken.STATUS_RSVP_NO
                other.allow_upload = False
                other.save(update_fields=["status", "allow_upload", "updated_at"])
        if session_key in request.session:
            del request.session[session_key]
            request.session.modified = True
    messages.success(request, "Multumim! Ti-am inregistrat raspunsul.")
    # Notificare in-app catre organizator
    try:
        notifica_rsvp_nou(invitatie, response)
    except Exception:
        pass
    redirect_kwargs = redirect_kwargs or {}
    return redirect(redirect_name, **redirect_kwargs)


# ---------------------------------------------------------------------------
# Model introspection helper
# ---------------------------------------------------------------------------

def _model_has_field(model, field_name: str) -> bool:
    try:
        model._meta.get_field(field_name)
        return True
    except FieldDoesNotExist:
        return False


# ---------------------------------------------------------------------------
# Event access / permission helpers
# ---------------------------------------------------------------------------

FREE_EVENTS_ALLOWED = getattr(_dj_settings, "FREE_EVENTS_ALLOWED", 1)  # câte evenimente gratuite are un user nou


def _get_user_event_allowance(user) -> int:
    """
    Returnează câte evenimente poate crea userul în total
    (gratuit + cumpărate). Suma max_events din toate Purchase-urile plătite
    plus FREE_EVENTS_ALLOWED dacă nu are niciun purchase.
    """
    paid = Purchase.objects.filter(user=user, status=Purchase.STATUS_PAID).select_related("plan")
    if not paid.exists():
        return FREE_EVENTS_ALLOWED
    return sum(p.plan.max_events for p in paid)


def _user_can_create_event(user) -> tuple[bool, str]:
    """
    Returnează (True, '') dacă userul poate crea un eveniment nou.
    Returnează (False, mesaj) dacă a atins limita.
    """
    current_count = Invitatie.objects.filter(owner=user).count()
    allowance = _get_user_event_allowance(user)
    if current_count < allowance:
        return True, ""
    if allowance == FREE_EVENTS_ALLOWED:
        return False, (
            f"Ai atins limita de {FREE_EVENTS_ALLOWED} eveniment(e) gratuit(e). "
            "Cumpără un pachet pentru a crea mai multe."
        )
    return False, (
        f"Ai atins limita de {allowance} eveniment(e) permise de pachetele tale. "
        "Cumpără un pachet suplimentar pentru mai multe."
    )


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


def _resolve_currency_code(event: Invitatie, user) -> str:
    if event and getattr(event, "currency", None):
        return event.currency
    profile = getattr(user, "profile", None)
    if profile and getattr(profile, "currency", None):
        return profile.currency
    return Invitatie.CURRENCY_RON
