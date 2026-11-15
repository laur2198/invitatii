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
# Gallery constants — valori preluate din settings (cu fallback pentru siguranta)
# ---------------------------------------------------------------------------
from django.conf import settings as _dj_settings
from core.services.mese import (  # noqa: F401 — re-export temporar, de șters
    _compute_seating_summary,
)
from core.services.buget import (  # noqa: F401 — re-export temporar, de șters
    _resolve_currency_code,
)
from core.services.pachete import (  # noqa: F401 — re-export temporar, de șters
    FREE_EVENTS_ALLOWED,
    _get_user_event_allowance,
    _user_can_create_event,
)
from core.services.acces import (  # noqa: F401 — re-export temporar, de șters
    _get_accessible_events,
    get_user_role,
    user_can_access_event,
    user_has_perm,
    ACTIVE_INV_SESSION_KEY,
    _get_selected_event,
    _resolve_invitation,
)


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
from core.services.galerie import (  # noqa: F401 — re-export temporar, de șters
    INVITATION_MEDIA_FIELDS,
    _gather_invitation_media,
    GALLERY_MEDIA_PAGE_SIZE,
    GALLERY_MAX_FILE_SIZE,
    GALLERY_MAX_FILES_PER_REQUEST,
    GALLERY_MAX_MEDIA_PER_INVITATION,
    GALLERY_ALLOWED_IMAGE_TYPES,
    GALLERY_ALLOWED_VIDEO_TYPES,
    GALLERY_ALLOWED_TYPES,
    GALLERY_ALLOWED_IMAGE_EXTENSIONS,
    GALLERY_ALLOWED_VIDEO_EXTENSIONS,
    GALLERY_ALLOWED_EXTENSIONS,
    GALLERY_MAX_MP,
    ACCESS_STATE_ALLOWED,
    ACCESS_STATE_MISSING_TOKEN,
    ACCESS_STATE_INVALID,
    ACCESS_STATE_RSVP_NO,
    ACCESS_STATE_NOT_PRESENT,
    ACCESS_STATE_REVOKED,
    GALLERY_SESSION_PREFIX,
    _compress_gallery_image,
    _gallery_session_key,
    _guest_display_name,
    _generate_gallery_token,
    _find_token_by_guest,
    _ensure_gallery_token,
    _mark_token_status,
    _build_gallery_access_url,
    _serialize_gallery_media,
    _serialize_fallback_asset,
    _get_gallery_media_page,
)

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
