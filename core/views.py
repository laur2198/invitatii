import csv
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
from django.core.mail import mail_admins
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
from django.utils.safestring import mark_safe
from django.utils.timezone import localtime
from django.views.decorators.http import require_GET, require_http_methods, require_POST
from django.views.generic import CreateView, DeleteView, ListView, UpdateView
from django.core.exceptions import FieldDoesNotExist, ValidationError

from core.forms import (
    BudgetCategoryForm,
    BudgetCurrencyForm,
    BudgetItemForm,
    InvitatieForm,
    SignupForm,
)
from core.models import (
    BudgetCategory,
    BudgetItem,
    ContactRequest,
    GalleryAccessToken,
    GalleryMedia,
    Invitatie,
    Raspunsuri,
    SeatingPlan,
    Templates,
)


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


GALLERY_MEDIA_PAGE_SIZE = 16
GALLERY_MAX_FILE_SIZE = 25 * 1024 * 1024  # 25 MB
GALLERY_MAX_FILES_PER_REQUEST = 10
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
GALLERY_MAX_MEDIA_PER_INVITATION = 500

ACCESS_STATE_ALLOWED = "ALLOWED"
ACCESS_STATE_MISSING_TOKEN = "MISSING_TOKEN"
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
    return {
        "id": str(media.id),
        "album_id": str(invitation.id),
        "url_web": base_url,
        "url_retina": base_url,
        "url_original_private": base_url,
        "caption": media.caption or "",
        "tags": media.media_type or "",
        "likes_count": 0,
        "uploaded_by_role": "host"
        if media.owner_id == (invitation.owner_id or 0)
        else "guest",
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


def _get_gallery_media_page(invitation: Invitatie, page: int, page_size: int = GALLERY_MEDIA_PAGE_SIZE):
    qs = GalleryMedia.objects.filter(invitation=invitation, approved=True).order_by("-created_at")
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


# --- RSVP helper -------------------------------------------------------------
def _process_rsvp_submission(request, invitatie, redirect_name, redirect_kwargs=None):
    if request.method != "POST":
        return None
    confirmare = _parse_confirmare(request.POST.get("confirmare"))

    nume = (request.POST.get("nume") or "").strip()
    prenume = (request.POST.get("prenume") or "").strip()
    nr_raw = (request.POST.get("numar_persoane") or "").strip()
    mesaj = (request.POST.get("mesaj") or "").strip()

    errors = []
    if confirmare is None:
        errors.append("Alege dacă poți veni (Da/Nu).")
    if not nume:
        errors.append("Completează numele.")
    if not prenume:
        errors.append("Completează prenumele.")

    numar_persoane = _parse_positive_int(nr_raw, default=None, strict=True)
    if numar_persoane is None:
        errors.append("Numărul de persoane trebuie să fie un număr întreg.")

    if errors:
        for error in errors:
            messages.error(request, error)
        return None

    response = Raspunsuri.objects.create(
        invitatie=invitatie,
        confirmare=confirmare,
        nume=nume,
        prenume=prenume,
        numar_persoane=numar_persoane,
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
    redirect_kwargs = redirect_kwargs or {}
    return redirect(redirect_name, **redirect_kwargs)

# --- Public pages ------------------------------------------------------------
def home_viewer(request):
    return render(request, "index.html")

def terms_viewer(request):
    return render(request, "legal/terms.html")


def privacy_viewer(request):
    return render(request, "legal/privacy.html")


def contact_viewer(request):
    return render(request, "contact.html")


@require_POST
def contact_submit_api(request):
    content_type = (request.content_type or "").split(";", 1)[0].strip()
    if content_type == "application/json":
        try:
            payload = json.loads(request.body.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return JsonResponse({"errors": {"__all__": "Datele trimise nu sunt valide."}}, status=400)
    else:
        payload = request.POST.dict()

    # Honeypot
    if payload.get("website"):
        return JsonResponse({"ok": True})

    name = (payload.get("name") or "").strip()
    email = (payload.get("email") or "").strip()
    phone = (payload.get("phone") or "").strip()
    event_type = (payload.get("event") or "").strip()
    event_date_raw = (payload.get("date") or "").strip()
    guests_raw = (payload.get("guests") or "").strip()
    message = (payload.get("message") or "").strip()

    errors = {}

    if not name:
        errors["name"] = "Te rugăm să ne spui numele tău."

    if not email:
        errors["email"] = "Completează adresa de email."
    else:
        try:
            validate_email(email)
        except ValidationError:
            errors["email"] = "Adresa de email nu pare validă."

    allowed_event_types = {choice[0] for choice in ContactRequest.EVENT_TYPES}
    if not event_type:
        errors["event"] = "Selectează tipul evenimentului."
    elif event_type not in allowed_event_types:
        errors["event"] = "Tipul de eveniment selectat nu este valid."

    event_date = None
    if event_date_raw:
        event_date = parse_date(event_date_raw)
        if not event_date:
            errors["date"] = "Data trebuie în format YYYY-MM-DD."

    guests_estimate = None
    if guests_raw:
        try:
            guests_estimate = int(guests_raw)
            if guests_estimate <= 0:
                raise ValueError
        except (TypeError, ValueError):
            errors["guests"] = "Numărul estimativ de invitați trebuie să fie un număr pozitiv."

    if not message:
        errors["message"] = "Scrie pe scurt cum te putem ajuta."

    if errors:
        return JsonResponse({"errors": errors}, status=400)

    metadata = {
        "request_ip": request.META.get("REMOTE_ADDR", ""),
        "user_agent": request.META.get("HTTP_USER_AGENT", ""),
    }

    contact_request = ContactRequest.objects.create(
        name=name,
        email=email,
        phone=phone,
        event_type=event_type,
        event_date=event_date,
        guests_estimate=guests_estimate,
        message=message,
        metadata=metadata,
    )

    mail_body = [
        f"Nume: {name}",
        f"Email: {email}",
        f"Telefon: {phone or '-'}",
        f"Tip eveniment: {event_type}",
        f"Data estimată: {event_date.isoformat() if event_date else '-'}",
        f"Număr invitați: {guests_estimate or '-'}",
        "",
        "Mesaj:",
        message,
    ]
    try:
        mail_admins(
            subject=f"Cerere contact - {name}",
            message="\n".join(mail_body),
            fail_silently=True,
        )
    except Exception:
        # În modul de dezvoltare trimiterea poate eșua dacă nu există email backend configurat.
        pass

    return JsonResponse({"ok": True, "id": str(contact_request.id)})


def catalog_viewer(request):
    return render(request, "catalog.html")


# --- Templates & previews ----------------------------------------------------
def invitatie_viewer(request, model, id):
    invitation = _resolve_invitation(id)
    if not invitation:
        raise Http404("Invitatia nu a fost gasita.")

    template_map = {
        "belvedere_nocturn": "modele/belvedere_nocturn.html",
        "eden_modern": "modele/eden_modern.html",
        "adelina_alexandru": "modele/adelina_alexandru.html",
        "lalea": "modele/lalea.html",
    }
    alias_redirects = {
        "belvederenocturn": "belvedere_nocturn",
        "belvedere-nocturn": "belvedere_nocturn",
        "edenmodern": "eden_modern",
        "eden-modern": "eden_modern",
        "adelinaalexandru": "adelina_alexandru",
    }
    model_key = alias_redirects.get(model, model)
    template = template_map.get(model_key, "modele/belvedere_nocturn.html")

    return render(request, template, {"detalii": invitation, "obj": invitation})


def altceva_viewer(request):
    return render(request, "fisier.html")


class InvitatieCreateView(LoginRequiredMixin, CreateView):
    model = Invitatie
    template_name = "creare_invitatie.html"
    form_class = InvitatieForm

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["owner"] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return f"{reverse('edit')}?inv={self.object.id}"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["sidebar_active"] = "edit"
        context["is_create_view"] = True
        return context


class InvitatieListView(ListView):
    model = Templates
    template_name = "vizionare_invitatie.html"
    context_object_name = "invitatii"


class InvitatieUpdateView(LoginRequiredMixin, UpdateView):
    model = Invitatie
    form_class = InvitatieForm
    template_name = "utilizator/info_nunta.html"

    def get_queryset(self):
        return Invitatie.objects.filter(owner=self.request.user)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["owner"] = self.request.user
        return kwargs

    def get_object(self, queryset=None):
        queryset = queryset or self.get_queryset()
        invitation_id = self.request.GET.get("inv") or self.kwargs.get("pk")
        if invitation_id:
            return get_object_or_404(queryset, pk=invitation_id)
        invitation = queryset.order_by("-created_at").first()
        if invitation:
            return invitation
        raise Http404("Nu exista invitatii de editat.")

    def dispatch(self, request, *args, **kwargs):
        try:
            response = super().dispatch(request, *args, **kwargs)
        except Http404:
            messages.info(request, "Creeaza mai intai o invitatie.")
            return redirect("creare_invitatie")
        return response

    def get_success_url(self):
        return f"{reverse('edit')}?inv={self.object.id}"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["sidebar_active"] = "edit"
        context["current_invitation"] = self.object
        context["sidebar_active_invitation_id"] = str(self.object.id)
        context["is_create_view"] = False
        return context


class InvitatieDeleteView(LoginRequiredMixin, DeleteView):
    model = Invitatie
    template_name = "sterge_invitatie.html"
    success_url = reverse_lazy("dashboard")

    def get_queryset(self):
        return Invitatie.objects.filter(owner=self.request.user)

    def get_object(self, queryset=None):
        queryset = queryset or self.get_queryset()
        invitation_id = self.kwargs.get("pk") or self.request.GET.get("inv")
        if not invitation_id:
            raise Http404("Invitatia nu a fost gasita.")
        return get_object_or_404(queryset, pk=invitation_id)


def afisare_card(request):
    templates_qs = Templates.objects.all().order_by("titlu")
    unique_templates = []
    seen_aliases = set()
    for tpl in templates_qs:
        alias_key = tpl.alias or str(tpl.pk)
        if alias_key in seen_aliases:
            continue
        seen_aliases.add(alias_key)
        unique_templates.append(tpl)
    template_name = (
        "utilizator/catalog_dashboard.html"
        if request.user.is_authenticated
        else "catalog.html"
    )
    context = {"valori_dic": unique_templates}
    if request.user.is_authenticated:
        context["sidebar_active"] = "catalog"
        current_inv_id = request.GET.get("inv", "")
        if not current_inv_id:
            latest_inv = (
                Invitatie.objects.filter(owner=request.user)
                .order_by("-created_at")
                .only("id")
                .first()
            )
            if latest_inv:
                current_inv_id = str(latest_inv.id)
        context["current_invitation_id"] = current_inv_id
        if current_inv_id:
            context["sidebar_active_invitation_id"] = current_inv_id
    return render(request, template_name, context)


def _build_preview_invitation(template_obj):
    return SimpleNamespace(
        prenume_mireasa="Ana",
        nume_mireasa="Popescu",
        prenume_mire="Mihai",
        nume_mire="Ionescu",
        intro_miri="Cu drag, alături de familiile noastre",
        gand_miri="Abia așteptăm să sărbătorim împreună cu voi.",
        data_nunti=date(2026, 3, 21),
        oras="Cluj-Napoca",
        imagine_coperta=None,
        mireasa_poza=None,
        mire_poza=None,
        nume_nasa="Ioana Pop",
        nume_nas="Andrei Pop",
        gand_nasi="Suntem onorați să fim alături de voi.",
        nasa_poza=None,
        nas_poza=None,
        nume_mama_mireasa="Maria Popescu",
        nume_tata_mireasa="Ion Popescu",
        gand_parinti_mireasa="Cu drag și emoție vă așteptăm.",
        parinti_mireasa_mama_poza=None,
        parinti_mireasa_tata_poza=None,
        nume_mama_mire="Elena Ionescu",
        nume_tata_mire="Gheorghe Ionescu",
        gand_parinti_mire="Suntem recunoscători pentru sprijinul vostru.",
        parinti_mire_mama_poza=None,
        parinti_mire_tata_poza=None,
        civila_nume_locatie="Primăria Centrală",
        civila_ora="12:00",
        civila_link_maps="https://maps.google.com",
        civila_poza_locatie=None,
        biserica_nume="Biserica Sf. Mihail",
        ora_biserica="14:30",
        religioasa_link_maps="https://maps.google.com",
        religioasa_poza_locatie=None,
        locatie_eveniment="Hotel Grand Italia",
        ora_locatie="17:00",
        petrecere_link_maps="https://maps.google.com",
        petrecere_poza_locatie=None,
        rsvp_deadline=date(2026, 2, 28),
        sablon=template_obj.template_url,
    )


def afisare_model(request, model):
    preview = Templates.objects.get(alias=model)

    preview_obj = _build_preview_invitation(preview)

    return render(
        request,
        f"modele/{preview.template_url}",
        {
            "obj": preview_obj,
            "detalii": preview_obj,
            "is_preview": True,
            "template_alias": preview.alias,
        },
    )


@login_required
def sablon_viewer(request, sablon):
    template_info = get_object_or_404(Templates, alias=sablon)
    invitation_id = request.GET.get("inv", "")

    invitatie = None
    if invitation_id:
        invitatie = Invitatie.objects.filter(owner=request.user, id=invitation_id).first()
        if not invitatie:
            messages.error(request, "Invitatia selectata nu exista sau nu iti apartine.")
            return redirect("catalog")
    else:
        invitatie = (
            Invitatie.objects.filter(owner=request.user).order_by("-created_at").first()
        )
        if not invitatie:
            messages.warning(
                request,
                "Creeaza mai intai o invitatie pentru a aplica un sablon.",
            )
            return redirect("creare_invitatie")
        invitation_id = str(invitatie.id)

    invitatie.sablon = template_info.template_url
    invitatie.save(update_fields=["sablon"])
    messages.success(
        request,
        f"Sablonul '{template_info.titlu or template_info.alias}' a fost aplicat invitatiei.",
    )
    return redirect(f"{reverse('edit')}?inv={invitation_id}")


# --- Authentication ----------------------------------------------------------
def register_viewer(request):
    if request.method == "POST":
        form = SignupForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("dashboard")
    else:
        form = SignupForm()
    return render(request, "register.html", {"form": form})


def login_viewer(request):
    if request.method == "POST":
        form = AuthenticationForm(data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect("dashboard")
    else:
        form = AuthenticationForm()
    return render(request, "login.html", {"form": form})


@login_required
@require_POST
def logout_viewer(request):
    logout(request)
    messages.success(request, "Ai fost delogat cu succes.")
    return redirect("home")


# --- Dashboard & logged-in pages --------------------------------------------
def _model_has_field(model, field_name: str) -> bool:
    try:
        model._meta.get_field(field_name)
        return True
    except FieldDoesNotExist:
        return False


def _get_accessible_events(user):
    if not user or not user.is_authenticated:
        return Invitatie.objects.none()
    qs = Invitatie.objects.filter(owner=user)
    collaborator_fields = [
        "co_owner",
        "co_owners",
        "collaborator",
        "collaborators",
        "partner",
        "partners",
        "members",
        "event_members",
        "invitation_members",
    ]
    for field_name in collaborator_fields:
        if not _model_has_field(Invitatie, field_name):
            continue
        qs = qs | Invitatie.objects.filter(**{field_name: user})
    return qs.distinct().order_by("-created_at")


def user_can_access_event(user, event: Invitatie) -> bool:
    if not user or not user.is_authenticated or not event:
        return False
    if event.owner_id == user.id:
        return True
    collaborator_fields = [
        "co_owner",
        "co_owners",
        "collaborator",
        "collaborators",
        "partner",
        "partners",
        "members",
        "event_members",
        "invitation_members",
    ]
    for field_name in collaborator_fields:
        if not _model_has_field(Invitatie, field_name):
            continue
        try:
            related = getattr(event, field_name)
        except AttributeError:
            continue
        if hasattr(related, "filter") and related.filter(pk=user.pk).exists():
            return True
        if getattr(related, "id", None) == user.id:
            return True
    return False


def _get_selected_event(request):
    accessible_events = _get_accessible_events(request.user)
    requested_inv = (request.GET.get("inv") or request.POST.get("inv") or "").strip()
    if requested_inv:
        selected = accessible_events.filter(id=requested_inv).first()
        if selected:
            return selected, accessible_events, True
        return None, accessible_events, False
    return accessible_events.first(), accessible_events, True


def _resolve_currency_code(event: Invitatie, user) -> str:
    if event and getattr(event, "currency", None):
        return event.currency
    profile = getattr(user, "profile", None)
    if profile and getattr(profile, "currency", None):
        return profile.currency
    return Invitatie.CURRENCY_RON


def _seed_budget_categories(event: Invitatie):
    if BudgetCategory.objects.filter(event=event).exists():
        return
    default_names = [
        "Reception",
        "Apparel",
        "Photography",
        "Decorations",
        "Transportation",
        "Gifts",
        "Music",
        "Flowers",
        "Stationery / Printing",
        "Other Expenses",
    ]
    categories = [
        BudgetCategory(event=event, name=name, order=index + 1)
        for index, name in enumerate(default_names)
    ]
    BudgetCategory.objects.bulk_create(categories)


@login_required
def dashboard_viewer(request):
    invitatii = (
        Invitatie.objects.filter(owner=request.user)
        .annotate(responses_count=Count("raspunsuri"))
        .prefetch_related("raspunsuri")
        .order_by("-created_at")
    )
    raspunsuri_qs = (
        Raspunsuri.objects.filter(invitatie__owner=request.user)
        .select_related("invitatie")
        .order_by("-created_at")
    )

    active_invites = invitatii.filter(rsvp_activ=True).count()
    total_invites = invitatii.count()
    stats = raspunsuri_qs.aggregate(
        confirmed_people=Coalesce(
            Sum(
                Case(
                    When(confirmare=True, then="numar_persoane"),
                    default=0,
                    output_field=IntegerField(),
                )
            ),
            0,
        ),
        declined_people=Coalesce(
            Sum(
                Case(
                    When(confirmare=False, then="numar_persoane"),
                    default=0,
                    output_field=IntegerField(),
                )
            ),
            0,
        ),
    )
    confirmed_people = stats["confirmed_people"] or 0
    declined_people = stats["declined_people"] or 0
    responses_without_answer = invitatii.filter(responses_count=0).count()

    total_people = confirmed_people + declined_people
    occupancy_pct = round(confirmed_people * 100 / total_people) if total_people else 0

    now_ts = timezone.now()
    last_7 = now_ts - timedelta(days=7)
    confirmed_last_7 = (
        raspunsuri_qs.filter(confirmare=True, created_at__gte=last_7).aggregate(count=Count("id"))[
            "count"
        ]
        or 0
    )
    previous_confirmed = (
        raspunsuri_qs.filter(
            confirmare=True,
            created_at__gte=last_7 - timedelta(days=7),
            created_at__lt=last_7,
        ).aggregate(count=Count("id"))["count"]
        or 0
    )
    trend_confirmed = confirmed_last_7 - previous_confirmed

    recent_activity = list(raspunsuri_qs[:5])
    latest_invites = list(invitatii[:3])

    get_token(request)

    context = {
        "sidebar_active": "dashboard",
        "kpis": {
            "active": active_invites,
            "total": total_invites,
            "confirmed_people": confirmed_people,
            "declined_people": declined_people,
            "responses_without_answer": responses_without_answer,
            "occupancy_pct": occupancy_pct,
            "confirmed_last_7": confirmed_last_7,
            "trend_confirmed": trend_confirmed,
        },
        "recent_activity": recent_activity,
        "latest_invites": latest_invites,
    }
    return render(request, "utilizator/dashboard.html", context)


@login_required
@require_http_methods(["GET", "POST"])
def budget_summary(request):
    current_invitation, accessible_events, inv_ok = _get_selected_event(request)
    if not inv_ok:
        raise Http404("Invitatia nu a fost gasita.")
    if not current_invitation:
        messages.info(request, "Creeaza mai intai o invitatie pentru a folosi bugetul.")
        return redirect("creare_invitatie")

    if not user_can_access_event(request.user, current_invitation):
        raise Http404("Invitatia nu a fost gasita.")

    _seed_budget_categories(current_invitation)

    if request.method == "POST":
        currency_form = BudgetCurrencyForm(request.POST, instance=current_invitation)
        if currency_form.is_valid():
            currency_form.save(update_fields=["currency"])
            messages.success(request, "Moneda bugetului a fost actualizata.")
            return redirect(f"{reverse('budget_summary')}?inv={current_invitation.id}")
    else:
        currency_form = BudgetCurrencyForm(instance=current_invitation)

    categories = (
        BudgetCategory.objects.filter(event=current_invitation)
        .order_by("order", "name")
        .annotate(
            estimated_sum=Coalesce(Sum("items__estimated_amount"), Decimal("0.00")),
            actual_sum=Coalesce(Sum("items__actual_amount"), Decimal("0.00")),
            over_under_sum=ExpressionWrapper(
                Coalesce(Sum("items__estimated_amount"), Decimal("0.00"))
                - Coalesce(Sum("items__actual_amount"), Decimal("0.00")),
                output_field=DecimalField(max_digits=10, decimal_places=2),
            ),
        )
    )

    overall_totals = BudgetItem.objects.filter(
        category__event=current_invitation
    ).aggregate(
        estimated=Coalesce(Sum("estimated_amount"), Decimal("0.00")),
        actual=Coalesce(Sum("actual_amount"), Decimal("0.00")),
    )
    overall_estimated = overall_totals["estimated"]
    overall_actual = overall_totals["actual"]
    overall_over_under = overall_estimated - overall_actual
    progress_pct = (
        (overall_actual / overall_estimated) * 100
        if overall_estimated > 0
        else Decimal("0.00")
    )

    rsvp_yes = (
        Raspunsuri.objects.filter(
            invitatie=current_invitation, confirmare=True
        ).aggregate(total=Coalesce(Sum("numar_persoane"), 0))["total"]
        or 0
    )
    cost_per_guest = (
        (overall_actual / Decimal(rsvp_yes)) if rsvp_yes else Decimal("0.00")
    )

    chart_max = Decimal("0.00")
    chart_rows = []
    for category in categories:
        chart_max = max(chart_max, category.estimated_sum, category.actual_sum)
        chart_rows.append(
            {
                "name": category.name,
                "estimated": category.estimated_sum,
                "actual": category.actual_sum,
                "estimated_pct": Decimal("0.00"),
                "actual_pct": Decimal("0.00"),
            }
        )
    if chart_max == 0:
        chart_max = Decimal("1.00")
    for row in chart_rows:
        row["estimated_pct"] = (row["estimated"] / chart_max) * 100
        row["actual_pct"] = (row["actual"] / chart_max) * 100

    currency_code = _resolve_currency_code(current_invitation, request.user)

    context = {
        "sidebar_active": "budget",
        "current_invitation": current_invitation,
        "accessible_events": accessible_events,
        "categories": categories,
        "currency_form": currency_form,
        "currency_code": currency_code,
        "overall": {
            "estimated": overall_estimated,
            "actual": overall_actual,
            "over_under": overall_over_under,
        },
        "widgets": {
            "progress_pct": progress_pct,
            "rsvp_yes": rsvp_yes,
            "cost_per_guest": cost_per_guest,
        },
        "chart_rows": chart_rows,
        "chart_max": chart_max,
        "inv_query": f"inv={current_invitation.id}",
    }
    context["sidebar_active_invitation_id"] = str(current_invitation.id)
    return render(request, "dashboard/budget/summary.html", context)


@login_required
def budget_category_detail(request, category_id: int):
    category = get_object_or_404(BudgetCategory, id=category_id)
    if not user_can_access_event(request.user, category.event):
        raise Http404("Invitatia nu a fost gasita.")

    base_items = category.items.all()
    items = base_items.select_related("vendor_ref")
    q = (request.GET.get("q") or "").strip()
    if q:
        items = items.filter(
            Q(title__icontains=q)
            | Q(vendor__icontains=q)
            | Q(vendor_ref__name__icontains=q)
        )
    sort = (request.GET.get("sort") or "").strip()
    direction = (request.GET.get("dir") or "asc").lower()
    order_prefix = "-" if direction == "desc" else ""
    if sort == "estimated":
        items = items.order_by(f"{order_prefix}estimated_amount")
    elif sort == "actual":
        items = items.order_by(f"{order_prefix}actual_amount")
    elif sort == "over":
        items = items.annotate(
            over_under=ExpressionWrapper(
                F("estimated_amount") - F("actual_amount"),
                output_field=DecimalField(max_digits=10, decimal_places=2),
            )
        ).order_by(f"{order_prefix}over_under")
    else:
        items = items.order_by("created_at")

    totals = base_items.aggregate(
        estimated=Coalesce(Sum("estimated_amount"), Decimal("0.00")),
        actual=Coalesce(Sum("actual_amount"), Decimal("0.00")),
    )
    totals["over_under"] = totals["estimated"] - totals["actual"]

    currency_code = _resolve_currency_code(category.event, request.user)
    querystring = request.GET.copy()
    querystring["inv"] = str(category.event_id)

    context = {
        "sidebar_active": "budget",
        "category": category,
        "items": items,
        "totals": totals,
        "currency_code": currency_code,
        "querystring": querystring.urlencode(),
        "search_query": q,
        "sort": sort,
        "direction": direction,
        "inv_query": f"inv={category.event_id}",
        "current_invitation": category.event,
        "accessible_events": _get_accessible_events(request.user),
    }
    context["sidebar_active_invitation_id"] = str(category.event_id)
    return render(request, "dashboard/budget/category_detail.html", context)


@login_required
@require_http_methods(["GET", "POST"])
def budget_item_create(request, category_id: int):
    category = get_object_or_404(BudgetCategory, id=category_id)
    if not user_can_access_event(request.user, category.event):
        raise Http404("Invitatia nu a fost gasita.")
    return_querystring = request.GET.copy()
    return_querystring["inv"] = str(category.event_id)
    if request.method == "POST":
        form = BudgetItemForm(request.POST, request.FILES, event=category.event)
        if form.is_valid():
            item = form.save(commit=False)
            item.category = category
            item.save()
            messages.success(request, "Item adaugat in buget.")
            return redirect(
                f"{reverse('budget_category_detail', kwargs={'category_id': category.id})}?{return_querystring.urlencode()}"
            )
    else:
        form = BudgetItemForm(event=category.event)

    context = {
        "sidebar_active": "budget",
        "form": form,
        "category": category,
        "is_edit": False,
        "inv_query": f"inv={category.event_id}",
        "return_querystring": return_querystring.urlencode(),
        "current_invitation": category.event,
        "accessible_events": _get_accessible_events(request.user),
    }
    context["sidebar_active_invitation_id"] = str(category.event_id)
    return render(request, "dashboard/budget/item_form.html", context)


@login_required
@require_http_methods(["GET", "POST"])
def budget_item_edit(request, item_id: int):
    item = get_object_or_404(BudgetItem, id=item_id)
    if not user_can_access_event(request.user, item.category.event):
        raise Http404("Invitatia nu a fost gasita.")
    return_querystring = request.GET.copy()
    return_querystring["inv"] = str(item.category.event_id)
    if request.method == "POST":
        form = BudgetItemForm(
            request.POST, request.FILES, instance=item, event=item.category.event
        )
        if form.is_valid():
            form.save()
            messages.success(request, "Item actualizat.")
            return redirect(
                f"{reverse('budget_category_detail', kwargs={'category_id': item.category_id})}?{return_querystring.urlencode()}"
            )
    else:
        form = BudgetItemForm(instance=item, event=item.category.event)

    context = {
        "sidebar_active": "budget",
        "form": form,
        "category": item.category,
        "item": item,
        "is_edit": True,
        "inv_query": f"inv={item.category.event_id}",
        "return_querystring": return_querystring.urlencode(),
        "current_invitation": item.category.event,
        "accessible_events": _get_accessible_events(request.user),
    }
    context["sidebar_active_invitation_id"] = str(item.category.event_id)
    return render(request, "dashboard/budget/item_form.html", context)


@login_required
@require_http_methods(["GET", "POST"])
def budget_item_delete(request, item_id: int):
    item = get_object_or_404(BudgetItem, id=item_id)
    if not user_can_access_event(request.user, item.category.event):
        raise Http404("Invitatia nu a fost gasita.")
    return_querystring = request.GET.copy()
    return_querystring["inv"] = str(item.category.event_id)
    if request.method == "POST":
        category_id = item.category_id
        event_id = item.category.event_id
        item.delete()
        messages.success(request, "Item sters din buget.")
        return redirect(
            f"{reverse('budget_category_detail', kwargs={'category_id': category_id})}?{return_querystring.urlencode()}"
        )

    context = {
        "sidebar_active": "budget",
        "item": item,
        "category": item.category,
        "inv_query": f"inv={item.category.event_id}",
        "return_querystring": return_querystring.urlencode(),
        "current_invitation": item.category.event,
        "accessible_events": _get_accessible_events(request.user),
    }
    context["sidebar_active_invitation_id"] = str(item.category.event_id)
    return render(request, "dashboard/budget/confirm_delete.html", context)


@login_required
@require_http_methods(["GET", "POST"])
def budget_category_create(request):
    current_invitation, accessible_events, inv_ok = _get_selected_event(request)
    if not inv_ok:
        raise Http404("Invitatia nu a fost gasita.")
    if not current_invitation:
        messages.info(request, "Creeaza mai intai o invitatie pentru a folosi bugetul.")
        return redirect("creare_invitatie")
    if not user_can_access_event(request.user, current_invitation):
        raise Http404("Invitatia nu a fost gasita.")

    if request.method == "POST":
        form = BudgetCategoryForm(request.POST)
        if form.is_valid():
            category = form.save(commit=False)
            category.event = current_invitation
            if not category.order:
                last_order = (
                    BudgetCategory.objects.filter(event=current_invitation)
                    .aggregate(max_order=Coalesce(Max("order"), 0))
                    .get("max_order")
                    or 0
                )
                category.order = last_order + 1
            category.save()
            messages.success(request, "Categoria a fost creata.")
            return redirect(f"{reverse('budget_summary')}?inv={current_invitation.id}")
    else:
        form = BudgetCategoryForm()

    currency_code = _resolve_currency_code(current_invitation, request.user)
    context = {
        "sidebar_active": "budget",
        "form": form,
        "current_invitation": current_invitation,
        "accessible_events": accessible_events,
        "currency_code": currency_code,
        "inv_query": f"inv={current_invitation.id}",
        "is_edit": False,
    }
    context["sidebar_active_invitation_id"] = str(current_invitation.id)
    return render(request, "dashboard/budget/category_form.html", context)


@login_required
@require_http_methods(["GET", "POST"])
def budget_category_edit(request, category_id: int):
    category = get_object_or_404(BudgetCategory, id=category_id)
    if not user_can_access_event(request.user, category.event):
        raise Http404("Invitatia nu a fost gasita.")

    if request.method == "POST":
        form = BudgetCategoryForm(request.POST, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, "Categoria a fost actualizata.")
            return redirect(f"{reverse('budget_summary')}?inv={category.event_id}")
    else:
        form = BudgetCategoryForm(instance=category)

    currency_code = _resolve_currency_code(category.event, request.user)
    context = {
        "sidebar_active": "budget",
        "form": form,
        "category": category,
        "current_invitation": category.event,
        "accessible_events": _get_accessible_events(request.user),
        "currency_code": currency_code,
        "inv_query": f"inv={category.event_id}",
        "is_edit": True,
    }
    context["sidebar_active_invitation_id"] = str(category.event_id)
    return render(request, "dashboard/budget/category_form.html", context)


@login_required
@require_http_methods(["GET", "POST"])
def budget_category_delete(request, category_id: int):
    category = get_object_or_404(BudgetCategory, id=category_id)
    if not user_can_access_event(request.user, category.event):
        raise Http404("Invitatia nu a fost gasita.")

    if request.method == "POST":
        event_id = category.event_id
        category.delete()
        messages.success(request, "Categoria a fost stearsa.")
        return redirect(f"{reverse('budget_summary')}?inv={event_id}")

    context = {
        "sidebar_active": "budget",
        "category": category,
        "current_invitation": category.event,
        "accessible_events": _get_accessible_events(request.user),
        "inv_query": f"inv={category.event_id}",
    }
    context["sidebar_active_invitation_id"] = str(category.event_id)
    return render(request, "dashboard/budget/category_confirm_delete.html", context)


def _swap_category_order(first: BudgetCategory, second: BudgetCategory):
    first.order, second.order = second.order, first.order
    first.save(update_fields=["order"])
    second.save(update_fields=["order"])


@login_required
def budget_category_move_up(request, category_id: int):
    category = get_object_or_404(BudgetCategory, id=category_id)
    if not user_can_access_event(request.user, category.event):
        raise Http404("Invitatia nu a fost gasita.")

    neighbor = (
        BudgetCategory.objects.filter(event=category.event, order__lt=category.order)
        .order_by("-order")
        .first()
    )
    if neighbor:
        _swap_category_order(category, neighbor)
    return redirect(f"{reverse('budget_summary')}?inv={category.event_id}")


@login_required
def budget_category_move_down(request, category_id: int):
    category = get_object_or_404(BudgetCategory, id=category_id)
    if not user_can_access_event(request.user, category.event):
        raise Http404("Invitatia nu a fost gasita.")

    neighbor = (
        BudgetCategory.objects.filter(event=category.event, order__gt=category.order)
        .order_by("order")
        .first()
    )
    if neighbor:
        _swap_category_order(category, neighbor)
    return redirect(f"{reverse('budget_summary')}?inv={category.event_id}")


@login_required
def budget_export_summary(request):
    current_invitation, _, inv_ok = _get_selected_event(request)
    if not inv_ok:
        raise Http404("Invitatia nu a fost gasita.")
    if not current_invitation or not user_can_access_event(request.user, current_invitation):
        raise Http404("Invitatia nu a fost gasita.")

    currency_code = _resolve_currency_code(current_invitation, request.user)
    items = (
        BudgetItem.objects.filter(category__event=current_invitation)
        .select_related("category", "vendor_ref")
        .order_by("category__order", "created_at")
    )

    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="budget-summary.csv"'
    writer = csv.writer(response)
    writer.writerow(
        ["currency", "category", "title", "vendor", "estimated", "actual", "over_under"]
    )
    for item in items:
        vendor_name = item.vendor_ref.name if item.vendor_ref else item.vendor
        writer.writerow(
            [
                currency_code,
                item.category.name,
                item.title,
                vendor_name,
                item.estimated_amount,
                item.actual_amount,
                item.over_under,
            ]
        )
    return response


@login_required
def budget_export_category(request, category_id: int):
    category = get_object_or_404(BudgetCategory, id=category_id)
    if not user_can_access_event(request.user, category.event):
        raise Http404("Invitatia nu a fost gasita.")

    currency_code = _resolve_currency_code(category.event, request.user)
    items = (
        category.items.select_related("vendor_ref")
        .order_by("created_at")
    )

    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="budget-{category.id}.csv"'
    writer = csv.writer(response)
    writer.writerow(
        ["currency", "category", "title", "vendor", "estimated", "actual", "over_under"]
    )
    for item in items:
        vendor_name = item.vendor_ref.name if item.vendor_ref else item.vendor
        writer.writerow(
            [
                currency_code,
                category.name,
                item.title,
                vendor_name,
                item.estimated_amount,
                item.actual_amount,
                item.over_under,
            ]
        )
    return response


@login_required
def organizare_mese_viewer(request):
    invitatii_queryset = Invitatie.objects.filter(owner=request.user).order_by("created_at")
    available_invitations = []
    invitation_lookup = {}
    for inv in invitatii_queryset:
        label = str(inv)
        invitation_lookup[str(inv.id)] = inv
        available_invitations.append({"id": str(inv.id), "label": label})
    requested_inv = request.GET.get("inv")
    current_invitation = None
    if requested_inv and requested_inv in invitation_lookup:
        current_invitation = invitation_lookup[requested_inv]
    if not current_invitation:
        current_invitation = invitatii_queryset.first()
    current_invitation_id = str(current_invitation.id) if current_invitation else ""

    confirmed_base_qs = Raspunsuri.objects.filter(invitatie__owner=request.user, confirmare=True)
    if current_invitation:
        confirmed_base_qs = confirmed_base_qs.filter(invitatie=current_invitation)
    confirmed_guests_qs = confirmed_base_qs.select_related("invitatie").order_by(
        "invitatie__data_nunti", "nume", "prenume"
    )

    confirmed = []
    for guest in confirmed_guests_qs:
        name = " ".join(filter(None, [guest.nume, guest.prenume])) or "Invitat"
        group = guest.invitatie.oras or "Invitați confirmați"
        count = max(1, guest.numar_persoane or 1)
        confirmed.append(
            {
                "id": str(guest.id),
                "name": name,
                "group": group,
                "count": count,
            }
        )

    plan, created = SeatingPlan.objects.get_or_create(
        owner=request.user,
        invitatie=current_invitation,
        defaults={"data": {"tables": [], "unassigned": confirmed}},
    )
    plan_data = plan.data or {"tables": [], "unassigned": []}
    plan_data.setdefault("tables", [])
    plan_data.setdefault("unassigned", [])

    db_by_id = {guest["id"]: guest for guest in confirmed}
    seen_ids = set()
    plan_modified = created

    for table in plan_data["tables"]:
        table["guests"] = table.get("guests", [])
        new_guests = []
        for guest in table["guests"]:
            guest_id = str(guest.get("id"))
            info = db_by_id.get(guest_id)
            if not info:
                plan_modified = True
                continue
            merged = {
                "id": guest_id,
                "name": info["name"],
                "group": info["group"],
                "count": info["count"],
            }
            if guest != merged:
                plan_modified = True
            new_guests.append(merged)
            seen_ids.add(guest_id)
        table["guests"] = new_guests

    new_unassigned = []
    for guest in plan_data["unassigned"]:
        guest_id = str(guest.get("id"))
        info = db_by_id.get(guest_id)
        if not info or guest_id in seen_ids:
            if info is None:
                plan_modified = True
            continue
        merged = {
            "id": guest_id,
            "name": info["name"],
            "group": info["group"],
            "count": info["count"],
        }
        if guest != merged:
            plan_modified = True
        new_unassigned.append(merged)
        seen_ids.add(guest_id)

    for guest in confirmed:
        if guest["id"] not in seen_ids:
            new_unassigned.append(guest)
            seen_ids.add(guest["id"])
            plan_modified = True

    plan_data["unassigned"] = new_unassigned

    summary = _compute_seating_summary(plan_data)

    if plan_modified:
        plan.data = plan_data
        plan.save(update_fields=["data", "updated_at"])

    context = {
        "sidebar_active": "organizare_mese",
        "initial_state_json": mark_safe(json.dumps(plan_data)),
        "summary": summary,
        "summary_json": mark_safe(json.dumps(summary)),
        "available_invitations": available_invitations,
        "current_invitation": current_invitation,
        "current_invitation_id": current_invitation_id,
        "has_invitation": current_invitation is not None,
    }
    if current_invitation:
        context["sidebar_active_invitation_id"] = str(current_invitation.id)
    return render(request, "utilizator/organizare_mese.html", context)


@login_required
@require_http_methods(["GET", "POST"])
def organizare_mese_api(request):
    invitation_id = request.GET.get("inv") or request.POST.get("inv") or None
    invitation = None
    if invitation_id:
        try:
            invitation = Invitatie.objects.get(owner=request.user, id=invitation_id)
        except Invitatie.DoesNotExist:
            return JsonResponse({"error": "Invitația nu a fost găsită"}, status=404)

    plan, _ = SeatingPlan.objects.get_or_create(
        owner=request.user,
        invitatie=invitation,
        defaults={"data": {"tables": [], "unassigned": []}},
    )

    if request.method == "GET":
        data = plan.data or {"tables": [], "unassigned": []}
        return JsonResponse({"data": data, "summary": _compute_seating_summary(data)})

    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"error": "Invalid JSON payload"}, status=400)

    data = payload.get("data")
    if not isinstance(data, dict):
        return JsonResponse({"error": "Invalid data format"}, status=400)

    data.setdefault("tables", [])
    data.setdefault("unassigned", [])
    plan.data = data
    plan.save(update_fields=["data", "updated_at"])

    return JsonResponse({"ok": True, "summary": _compute_seating_summary(data)})


@login_required
def galerie_foto_viewer(request):
    invitatii = Invitatie.objects.filter(owner=request.user).order_by("-created_at")

    albums = []
    media_items = []
    for invitatie in invitatii:
        assets = _gather_invitation_media(invitatie)
        if assets:
            slug_public = invitatie.link_personalizat or str(invitatie.id)
            public_url = reverse("galerie_publica", kwargs={"slug_or_id": slug_public})
            albums.append(
                {
                    "id": str(invitatie.id),
                    "title": str(invitatie),
                    "count": len(assets),
                    "created_at": invitatie.created_at,
                    "public_url": public_url,
                    "preview_url": f"{public_url}?preview=1",
                    "edit_url": f"{reverse('edit')}?inv={invitatie.id}",
                }
            )
            for asset in assets:
                media_items.append(
                    {
                        "invitation": str(invitatie),
                        "invitation_id": str(invitatie.id),
                        "url": asset["url"],
                        "label": asset["label"],
                        "type": "photo",
                    }
                )

    context = {
        "sidebar_active": "galerie_foto",
        "albums": albums,
        "media_items": media_items,
        "invitatii": invitatii,
        "total_albums": len(albums),
        "total_media": len(media_items),
    }
    return render(request, "utilizator/galerie_foto.html", context)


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

    page = _parse_positive_int(request.GET.get("page"), default=1, minimum=1)
    items, has_next, total, _ = _get_gallery_media_page(invitation, page)

    return JsonResponse(
        {
            "items": items,
            "page": page,
            "has_next": has_next,
            "total": total,
        },
        json_dumps_params={"cls": DjangoJSONEncoder},
    )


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
                f"{uploaded.name}: fisierul depaseste limita de 25 MB."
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
        saved_items.append(_serialize_gallery_media(media, invitation))

    status_code = 200 if saved_items else 400
    response_payload = {"items": saved_items}
    if errors:
        response_payload["errors"] = errors

    return JsonResponse(
        response_payload,
        status=status_code,
        json_dumps_params={"cls": DjangoJSONEncoder},
    )


class CreateViewInfo(LoginRequiredMixin, UpdateView):
    model = Invitatie
    form_class = InvitatieForm
    template_name = "utilizator/info_nunta.html"
    success_url = reverse_lazy("dashboard")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["owner"] = self.request.user
        return kwargs

    def get_object(self, queryset=None):
        queryset = queryset or Invitatie.objects.filter(owner=self.request.user)
        invitation_id = self.request.GET.get("inv") or self.kwargs.get("pk")
        if invitation_id:
            return get_object_or_404(queryset, pk=invitation_id)
        obj = queryset.order_by("-created_at").first()
        if obj:
            return obj
        raise Http404("No invitation available for editing.")

    def get(self, request, *args, **kwargs):
        try:
            return super().get(request, *args, **kwargs)
        except Http404:
            messages.info(request, "Creeaza mai intai o invitatie.")
            return redirect("creare_invitatie")

    def post(self, request, *args, **kwargs):
        try:
            return super().post(request, *args, **kwargs)
        except Http404:
            messages.info(request, "Creeaza mai intai o invitatie.")
            return redirect("creare_invitatie")

    def get_success_url(self):
        return f"{reverse('edit')}?inv={self.object.id}"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["sidebar_active"] = "edit"
        context["current_invitation"] = self.object
        context["sidebar_active_invitation_id"] = str(self.object.id)
        context["is_create_view"] = False
        return context


# --- Invitation detail & RSVP preview ---------------------------------------
def afisare_invitatie(request, user_id, nume_mireasa, nume_mire, data_nunti):
    data_obj = parse_date(data_nunti)
    if not data_obj:
        messages.error(request, "Data din link este invalidă (folosește YYYY-MM-DD).")
        return redirect("home")

    info_invitatie = Invitatie.objects.filter(
        owner_id=int(user_id),
        nume_mireasa=nume_mireasa,
        nume_mire=nume_mire,
        data_nunti=data_obj,
    ).first()

    if not info_invitatie:
        messages.error(request, "Invitația nu a fost găsită.")
        return redirect("home")

    if request.method == "POST":
        redirect_response = _process_rsvp_submission(
            request,
            info_invitatie,
            "afisare_invitatie",
            {
                "user_id": user_id,
                "nume_mireasa": nume_mireasa,
                "nume_mire": nume_mire,
                "data_nunti": data_nunti,
            },
        )
        if redirect_response:
            return redirect_response

    slug_public = info_invitatie.link_personalizat or str(info_invitatie.id)
    session_token = request.session.get(_gallery_session_key(info_invitatie.id), "")
    gallery_access_url = _build_gallery_access_url(request, info_invitatie, slug_public, session_token) if session_token else ""

    return render(
        request,
        f"modele/{info_invitatie.sablon}",
        {
            "obj": info_invitatie,
            "detalii": info_invitatie,
            "gallery_access_url": gallery_access_url,
            "is_preview": False,
        },
    )


# --- Invitation management ---------------------------------------------------
@login_required
def invitatiile_mele(request):
    """List logged-in user's invitations with filters and basic KPIs."""
    qs = (
        Invitatie.objects.filter(owner=request.user)
        .annotate(
            confirmed_people=Sum(
                Case(
                    When(
                        raspunsuri__confirmare=True,
                        then="raspunsuri__numar_persoane",
                    ),
                    default=0,
                    output_field=IntegerField(),
                )
            )
        )
    )

    q = (request.GET.get("q") or "").strip()
    if q:
        qs = qs.filter(
            Q(prenume_mireasa__icontains=q)
            | Q(prenume_mire__icontains=q)
            | Q(nume_mireasa__icontains=q)
            | Q(nume_mire__icontains=q)
            | Q(link_personalizat__icontains=q)
            | Q(oras__icontains=q)
        )

    status = (request.GET.get("status") or "").strip()
    if status == "live":
        qs = qs.filter(rsvp_activ=True)
    elif status == "draft":
        qs = qs.filter(rsvp_activ=False)

    sort = (request.GET.get("sort") or "").strip() or "-created_at"
    if sort not in {"-created_at", "data_nunti", "-confirmed_people"}:
        sort = "-created_at"
    qs = qs.order_by(sort)

    return render(
        request,
        "utilizator/invitatiile_mele.html",
        {"invitatii": qs, "sidebar_active": "invitatiile_mele"},
    )


@login_required
def raspunsurile_mele(request):
    """Review RSVP responses, allow manual additions, and export CSV."""
    if request.method == "POST":
        invitatie_id = request.POST.get("invitatie_id")
        inv = get_object_or_404(Invitatie, id=invitatie_id, owner=request.user)

        confirmare = _parse_confirmare(request.POST.get("confirmare"), default=True)
        nume = (request.POST.get("nume") or "").strip()
        prenume = (request.POST.get("prenume") or "").strip()
        nr_raw = (request.POST.get("numar_persoane") or "").strip()
        mesaj = (request.POST.get("mesaj") or "").strip()

        numar_persoane = _parse_positive_int(nr_raw, default=1)

        if nume and prenume:
            Raspunsuri.objects.create(
                invitatie=inv,
                confirmare=confirmare,
                nume=nume,
                prenume=prenume,
                numar_persoane=numar_persoane,
                mesaj=mesaj,
            )
        return redirect("raspunsurile_mele")

    invitatii = Invitatie.objects.filter(owner=request.user).order_by("-created_at")
    qs = (
        Raspunsuri.objects.filter(invitatie__owner=request.user)
        .select_related("invitatie")
        .order_by("-created_at")
    )

    q = (request.GET.get("q") or "").strip()
    if q:
        qs = qs.filter(
            Q(nume__icontains=q)
            | Q(prenume__icontains=q)
            | Q(mesaj__icontains=q)
            | Q(invitatie__prenume_mireasa__icontains=q)
            | Q(invitatie__prenume_mire__icontains=q)
        )

    status = (request.GET.get("status") or "").strip()
    if status == "confirmat":
        qs = qs.filter(confirmare=True)
    elif status == "nu_vine":
        qs = qs.filter(confirmare=False)

    inv_id = (request.GET.get("inv") or "").strip()
    if inv_id:
        qs = qs.filter(invitatie_id=inv_id)

    sort = (request.GET.get("sort") or "").strip() or "-created_at"
    if sort not in {"-created_at", "nume", "-numar_persoane"}:
        sort = "-created_at"
    qs = qs.order_by(sort)

    estimate_total = 120
    agg_confirmed = qs.aggregate(
        confirmed_people=Coalesce(
            Sum(
                Case(
                    When(confirmare=True, then="numar_persoane"),
                    default=0,
                    output_field=IntegerField(),
                )
            ),
            0,
        ),
        declined_count=Count(
            Case(When(confirmare=False, then=1), output_field=IntegerField())
        ),
    )
    confirmed_people = agg_confirmed["confirmed_people"]
    declined_count = agg_confirmed["declined_count"]
    confirmed_pct = (
        round(confirmed_people * 100 / estimate_total) if estimate_total else 0
    )
    declined_pct = (
        round(declined_count * 100 / estimate_total) if estimate_total else 0
    )
    no_reply = max(0, estimate_total - (confirmed_people + declined_count))
    no_reply_pct = round(no_reply * 100 / estimate_total) if estimate_total else 0

    now = timezone.now()
    last7 = Raspunsuri.objects.filter(
        invitatie__owner=request.user,
        created_at__gte=now - timedelta(days=7),
    ).count()

    if (request.GET.get("export") or "").lower() == "csv":
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="raspunsuri.csv"'
        writer = csv.writer(response)
        writer.writerow(
            ["Nume", "Prenume", "Confirmare", "Persoane", "Mesaj", "Data", "Invitație"]
        )
        for r in qs:
            writer.writerow(
                [
                    r.nume,
                    r.prenume,
                    "DA" if r.confirmare else "NU",
                    r.numar_persoane,
                    r.mesaj,
                    localtime(r.created_at).strftime("%d.%m.%Y %H:%M"),
                    str(r.invitatie),
                ]
            )
        return response

    context = {
        "invitatii": invitatii,
        "raspunsuri": qs,
        "estimate_total": estimate_total,
        "confirmed_people": confirmed_people,
        "confirmed_pct": confirmed_pct,
        "declined_count": declined_count,
        "declined_pct": declined_pct,
        "no_reply": no_reply,
        "no_reply_pct": no_reply_pct,
        "last7": last7,
        "now_str": localtime(now).strftime("%d.%m.%Y %H:%M"),
        "sidebar_active": "raspunsurile_mele",
    }
    return render(request, "raspunsurile_mele.html", context)


# --- Public invitation access ------------------------------------------------
def invitatie_publica_by_slug(request, slug_or_id: str):
    inv = Invitatie.objects.filter(link_personalizat=slug_or_id).first()
    if not inv:
        try:
            _ = UUID(slug_or_id)
            inv = get_object_or_404(Invitatie, id=slug_or_id)
        except ValueError:
            inv = None

    if not inv:
        return render(request, "404.html", status=404)

    redirect_response = _process_rsvp_submission(
        request,
        inv,
        "inv_publica",
        {"slug_or_id": slug_or_id},
    )
    if redirect_response:
        return redirect_response

    template_url = f"modele/{inv.sablon}"
    slug_public = inv.link_personalizat or str(inv.id)
    session_token = request.session.get(_gallery_session_key(inv.id), "")
    gallery_access_url = (
        _build_gallery_access_url(request, inv, slug_public, session_token)
        if session_token
        else ""
    )
    return render(
        request,
        template_url,
        {
            "obj": inv,
            "detalii": inv,
            "gallery_access_url": gallery_access_url,
            "is_preview": False,
        },
    )
