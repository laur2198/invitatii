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


# ---------------------------------------------------------------------------
# Model introspection helper
# ---------------------------------------------------------------------------

def _model_has_field(model, field_name: str) -> bool:
    try:
        model._meta.get_field(field_name)
        return True
    except FieldDoesNotExist:
        return False

from core.services.rsvp import (  # noqa: F401 — re-export temporar, de șters
    _parse_confirmare,
    _parse_positive_int,
    _process_rsvp_submission,
)