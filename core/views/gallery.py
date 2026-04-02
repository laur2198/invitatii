"""
Gallery views: authenticated gallery, public gallery, and related APIs.
"""
import io
import json
import re
import zipfile
from types import SimpleNamespace

import qrcode
from django.contrib.auth.decorators import login_required
from django.core.serializers.json import DjangoJSONEncoder
from django.db.models import Count, Q, Sum
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST, require_http_methods

from core.notificari import notifica_foto_noua
from core.models import (
    CerereStergere,
    GalleryAccessToken,
    GalleryMedia,
    GuestbookMessage,
    Invitatie,
)

from ._base import (
    ACCESS_STATE_ALLOWED,
    ACCESS_STATE_INVALID,
    ACCESS_STATE_MISSING_TOKEN,
    ACCESS_STATE_NOT_PRESENT,
    ACCESS_STATE_RSVP_NO,
    GALLERY_ALLOWED_TYPES,
    GALLERY_ALLOWED_VIDEO_TYPES,
    GALLERY_MAX_FILE_SIZE,
    GALLERY_MAX_FILES_PER_REQUEST,
    GALLERY_MAX_MEDIA_PER_INVITATION,
    _build_gallery_access_url,
    _compress_gallery_image,
    _gallery_session_key,
    _gather_invitation_media,
    _get_accessible_events,
    _get_gallery_media_page,
    _get_selected_event,
    _parse_positive_int,
    _resolve_invitation,
    _serialize_gallery_media,
)

# Permite doar caractere printabile Unicode; elimina null bytes si control chars
_SAFE_TEXT_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def _sanitize_uploader_name(value: str, max_length: int = 150) -> str:
    """Sterge caractere de control si taie la lungimea maxima."""
    from django.utils.html import strip_tags
    cleaned = strip_tags(value)           # elimina orice tag HTML
    cleaned = _SAFE_TEXT_RE.sub("", cleaned)  # elimina control chars
    return cleaned.strip()[:max_length]


@login_required
def galerie_foto_viewer(request):
    current_invitation, invitatii, _ = _get_selected_event(request)
    invitatii = invitatii.select_related("owner").order_by("-created_at")

    # Daca e selectata o invitatie specifica, afisam doar albumul ei
    invitations_to_show = (
        [current_invitation] if current_invitation else list(invitatii)
    )

    albums = []
    media_items = []
    for invitatie in invitations_to_show:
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
                    "stats_url": reverse("galerie_statistici", kwargs={"pk": str(invitatie.id)}),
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
        "current_invitation": current_invitation,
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


# ---------------------------------------------------------------------------
# 4.4 Moderare — aprobare / respingere per item (owner only)
# ---------------------------------------------------------------------------

@login_required
@require_POST
def galerie_moderare_api(request, slug_or_id: str):
    """Aprobă sau respinge un item din galerie. Payload: {media_id, action: 'approve'|'reject'}"""
    invitation = _resolve_invitation(slug_or_id)
    if not invitation:
        return JsonResponse({"error": "Invitatia nu a fost gasita"}, status=404)

    if not (request.user.is_staff or invitation.owner_id == request.user.id):
        return JsonResponse({"error": "Nu ai voie sa faci aceasta actiune"}, status=403)

    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"error": "Payload JSON invalid"}, status=400)

    media_id = payload.get("media_id")
    action = (payload.get("action") or "").strip().lower()

    if action not in ("approve", "reject"):
        return JsonResponse({"error": "Actiune invalida. Foloseste 'approve' sau 'reject'."}, status=400)

    try:
        media = GalleryMedia.objects.get(id=media_id, invitation=invitation)
    except (GalleryMedia.DoesNotExist, ValueError):
        return JsonResponse({"error": "Item-ul nu a fost gasit."}, status=404)

    if action == "approve":
        media.approved = True
        media.save(update_fields=["approved"])
        from ._log import log_activity
        from core.models import ActivityLog
        log_activity(invitation, request.user, ActivityLog.ACTION_PHOTO_APPROVED,
                     f"Aprobat: {media.original_name or str(media.id)}")
        return JsonResponse({"ok": True, "status": "approved", "id": str(media.id)})
    else:
        from ._log import log_activity
        from core.models import ActivityLog
        log_activity(invitation, request.user, ActivityLog.ACTION_PHOTO_REJECTED,
                     f"Respins: {media.original_name or str(media_id)}")
        media.delete()
        return JsonResponse({"ok": True, "status": "deleted", "id": str(media_id)})


@login_required
@require_POST
def galerie_auto_approve_api(request, slug_or_id: str):
    """Toggle auto-aprobare galerie. Payload: {enabled: true|false}"""
    invitation = _resolve_invitation(slug_or_id)
    if not invitation:
        return JsonResponse({"error": "Invitatia nu a fost gasita"}, status=404)

    if not (request.user.is_staff or invitation.owner_id == request.user.id):
        return JsonResponse({"error": "Nu ai voie sa faci aceasta actiune"}, status=403)

    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"error": "Payload JSON invalid"}, status=400)

    enabled = bool(payload.get("enabled", False))
    invitation.gallery_auto_approve = enabled
    invitation.save(update_fields=["gallery_auto_approve"])
    return JsonResponse({"ok": True, "gallery_auto_approve": enabled})


@login_required
@require_GET
def galerie_pending_api(request, slug_or_id: str):
    """Returnează itemele în așteptare (pending) pentru organizator."""
    invitation = _resolve_invitation(slug_or_id)
    if not invitation:
        return JsonResponse({"error": "Invitatia nu a fost gasita"}, status=404)

    if not (request.user.is_staff or invitation.owner_id == request.user.id):
        return JsonResponse({"error": "Nu ai voie sa faci aceasta actiune"}, status=403)

    pending_qs = GalleryMedia.objects.filter(invitation=invitation, approved=False).order_by("created_at")
    items = [_serialize_gallery_media(m, invitation) for m in pending_qs]
    return JsonResponse(
        {"items": items, "count": len(items)},
        encoder=DjangoJSONEncoder,
    )


# ---------------------------------------------------------------------------
# 4.5 Cerere ștergere
# ---------------------------------------------------------------------------

@require_POST
def galerie_cerere_stergere_api(request, slug_or_id: str):
    """Invitatul creează o cerere de ștergere pentru un item."""
    invitation = _resolve_invitation(slug_or_id)
    if not invitation:
        return JsonResponse({"error": "Invitatia nu a fost gasita"}, status=404)

    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"error": "Payload JSON invalid"}, status=400)

    media_id = payload.get("media_id")
    try:
        media = GalleryMedia.objects.get(id=media_id, invitation=invitation, approved=True)
    except (GalleryMedia.DoesNotExist, ValueError):
        return JsonResponse({"error": "Item-ul nu a fost gasit."}, status=404)

    solicitat_de_nume = (payload.get("nume") or "").strip()[:100]
    if not solicitat_de_nume:
        return JsonResponse({"error": "Numele solicitantului este obligatoriu."}, status=400)

    motiv_cod = (payload.get("motiv_cod") or CerereStergere.MOTIV_ALTUL).strip()
    if motiv_cod not in dict(CerereStergere.MOTIV_CHOICES):
        motiv_cod = CerereStergere.MOTIV_ALTUL

    cerere = CerereStergere.objects.create(
        item_galerie=media,
        solicitat_de_nume=solicitat_de_nume,
        solicitat_de_email=(payload.get("email") or "").strip()[:254],
        motiv_cod=motiv_cod,
        motiv_text=(payload.get("motiv_text") or "").strip()[:500],
    )
    return JsonResponse({"ok": True, "cerere_id": cerere.id})


@login_required
@require_POST
def galerie_cerere_stergere_procesa_api(request, slug_or_id: str, cerere_pk: int):
    """Organizatorul aprobă sau respinge o cerere de ștergere."""
    invitation = _resolve_invitation(slug_or_id)
    if not invitation:
        return JsonResponse({"error": "Invitatia nu a fost gasita"}, status=404)

    if not (request.user.is_staff or invitation.owner_id == request.user.id):
        return JsonResponse({"error": "Nu ai voie sa faci aceasta actiune"}, status=403)

    try:
        cerere = CerereStergere.objects.get(
            pk=cerere_pk, item_galerie__invitation=invitation, status=CerereStergere.STATUS_PENDING
        )
    except CerereStergere.DoesNotExist:
        return JsonResponse({"error": "Cererea nu a fost gasita."}, status=404)

    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"error": "Payload JSON invalid"}, status=400)

    action = (payload.get("action") or "").strip().lower()
    if action not in ("approve", "reject"):
        return JsonResponse({"error": "Actiune invalida."}, status=400)

    now = timezone.now()
    cerere.data_decizie = now
    cerere.mesaj_organizator = (payload.get("mesaj") or "").strip()[:500]

    if action == "approve":
        cerere.status = CerereStergere.STATUS_APPROVED
        cerere.save(update_fields=["status", "data_decizie", "mesaj_organizator"])
        cerere.item_galerie.delete()
        return JsonResponse({"ok": True, "status": "approved", "item_sters": True})
    else:
        cerere.status = CerereStergere.STATUS_REJECTED
        cerere.save(update_fields=["status", "data_decizie", "mesaj_organizator"])
        return JsonResponse({"ok": True, "status": "rejected", "item_sters": False})


@login_required
@require_GET
def galerie_cereri_stergere_list_api(request, slug_or_id: str):
    """Listează cererile de ștergere pending pentru un eveniment."""
    invitation = _resolve_invitation(slug_or_id)
    if not invitation:
        return JsonResponse({"error": "Invitatia nu a fost gasita"}, status=404)

    if not (request.user.is_staff or invitation.owner_id == request.user.id):
        return JsonResponse({"error": "Nu ai voie sa faci aceasta actiune"}, status=403)

    cereri = CerereStergere.objects.filter(
        item_galerie__invitation=invitation
    ).select_related("item_galerie").order_by("-data_cerere")

    status_filter = request.GET.get("status")
    if status_filter in (CerereStergere.STATUS_PENDING, CerereStergere.STATUS_APPROVED, CerereStergere.STATUS_REJECTED):
        cereri = cereri.filter(status=status_filter)

    data = [
        {
            "id": c.id,
            "media_id": str(c.item_galerie_id),
            "media_url": c.item_galerie.file.url if c.item_galerie.file else "",
            "solicitat_de_nume": c.solicitat_de_nume,
            "motiv_cod": c.motiv_cod,
            "motiv_text": c.motiv_text,
            "status": c.status,
            "data_cerere": c.data_cerere.isoformat(),
        }
        for c in cereri
    ]
    return JsonResponse(
        {"cereri": data, "count": len(data)},
        encoder=DjangoJSONEncoder,
    )


# ---------------------------------------------------------------------------
# 4.6 Guestbook
# ---------------------------------------------------------------------------

@require_http_methods(["GET", "POST"])
def galerie_guestbook_api(request, slug_or_id: str):
    invitation = _resolve_invitation(slug_or_id)
    if not invitation:
        return JsonResponse({"error": "Invitatia nu a fost gasita"}, status=404)

    if request.method == "GET":
        is_owner = request.user.is_authenticated and (
            request.user.is_staff or invitation.owner_id == request.user.id
        )
        qs = GuestbookMessage.objects.filter(invitation=invitation)
        if not is_owner:
            qs = qs.filter(approved=True)
        qs = qs.order_by("created_at")
        data = [
            {
                "id": m.id,
                "autor_nume": m.autor_nume,
                "mesaj": m.mesaj,
                "approved": m.approved,
                "created_at": m.created_at.isoformat(),
            }
            for m in qs
        ]
        pending_count = GuestbookMessage.objects.filter(invitation=invitation, approved=False).count() if is_owner else 0
        return JsonResponse(
            {"mesaje": data, "count": len(data), "pending_count": pending_count},
            encoder=DjangoJSONEncoder,
        )

    # POST — adaugă mesaj nou
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"error": "Payload JSON invalid"}, status=400)

    autor_nume = (payload.get("autor_nume") or "").strip()[:255]
    mesaj = (payload.get("mesaj") or "").strip()[:500]

    if not autor_nume:
        return JsonResponse({"error": "Numele este obligatoriu."}, status=400)
    if not mesaj:
        return JsonResponse({"error": "Mesajul nu poate fi gol."}, status=400)

    msg = GuestbookMessage.objects.create(
        invitation=invitation,
        autor_nume=autor_nume,
        autor_email=(payload.get("autor_email") or "").strip()[:254],
        mesaj=mesaj,
        approved=False,
    )
    return JsonResponse({"ok": True, "id": msg.id})


@login_required
@require_POST
def galerie_guestbook_modereaza_api(request, slug_or_id: str, mesaj_pk: int):
    """Organizatorul aprobă sau șterge un mesaj din guestbook."""
    invitation = _resolve_invitation(slug_or_id)
    if not invitation:
        return JsonResponse({"error": "Invitatia nu a fost gasita"}, status=404)

    if not (request.user.is_staff or invitation.owner_id == request.user.id):
        return JsonResponse({"error": "Nu ai voie sa faci aceasta actiune"}, status=403)

    try:
        msg = GuestbookMessage.objects.get(pk=mesaj_pk, invitation=invitation)
    except GuestbookMessage.DoesNotExist:
        return JsonResponse({"error": "Mesajul nu a fost gasit."}, status=404)

    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"error": "Payload JSON invalid"}, status=400)

    action = (payload.get("action") or "").strip().lower()
    if action == "approve":
        msg.approved = True
        msg.save(update_fields=["approved"])
        return JsonResponse({"ok": True, "status": "approved"})
    elif action == "delete":
        msg.delete()
        return JsonResponse({"ok": True, "status": "deleted"})
    return JsonResponse({"error": "Actiune invalida. Foloseste 'approve' sau 'delete'."}, status=400)


# ---------------------------------------------------------------------------
# 4.9 QR Code
# ---------------------------------------------------------------------------

@login_required
@require_GET
def galerie_qr_view(request, pk):
    """Generează QR code PNG pentru galeria publică a unui eveniment."""
    try:
        invitation = Invitatie.objects.get(pk=pk)
    except Invitatie.DoesNotExist:
        from django.http import Http404
        raise Http404

    if not (request.user.is_staff or invitation.owner_id == request.user.id):
        from django.http import Http404
        raise Http404

    slug_public = invitation.link_personalizat or str(invitation.id)
    gallery_url = request.build_absolute_uri(
        reverse("galerie_publica", kwargs={"slug_or_id": slug_public})
    )

    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=4,
    )
    qr.add_data(gallery_url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#172a1e", back_color="#fbf9f4")

    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    buffer.seek(0)

    filename = f"qr-galerie-{slug_public}.png"
    response = HttpResponse(buffer.read(), content_type="image/png")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


# ---------------------------------------------------------------------------
# 4.10 Statistici galerie
# ---------------------------------------------------------------------------

@login_required
@require_GET
def galerie_statistici_view(request, pk):
    """Pagina de statistici live pentru galeria unui eveniment."""
    try:
        invitation = Invitatie.objects.get(pk=pk)
    except Invitatie.DoesNotExist:
        from django.http import Http404
        raise Http404

    if not (request.user.is_staff or invitation.owner_id == request.user.id):
        from django.http import Http404
        raise Http404

    media_qs = GalleryMedia.objects.filter(invitation=invitation)
    total_media = media_qs.count()
    total_poze = media_qs.filter(media_type=GalleryMedia.TYPE_PHOTO).count()
    total_video = media_qs.filter(media_type=GalleryMedia.TYPE_VIDEO).count()
    total_pending = media_qs.filter(approved=False).count()
    total_approved = media_qs.filter(approved=True).count()

    # Contribuitori unici (după uploader_name, ignorând goale)
    contributori = (
        media_qs.filter(approved=True)
        .exclude(uploader_name="")
        .values("uploader_name")
        .annotate(cnt=Count("id"))
        .order_by("-cnt")
    )
    total_contributori = contributori.count()
    top_contributor = contributori.first()

    # Storage total (bytes)
    storage_bytes = media_qs.aggregate(total=Sum("size"))["total"] or 0
    storage_mb = round(storage_bytes / (1024 * 1024), 2)

    # Guestbook
    guestbook_qs = GuestbookMessage.objects.filter(invitation=invitation)
    total_mesaje_aprobate = guestbook_qs.filter(approved=True).count()
    total_mesaje_pending = guestbook_qs.filter(approved=False).count()

    # Cereri ștergere
    cereri_pending = CerereStergere.objects.filter(
        item_galerie__invitation=invitation, status=CerereStergere.STATUS_PENDING
    ).count()

    slug_public = invitation.link_personalizat or str(invitation.id)
    qr_url = reverse("galerie_qr", kwargs={"pk": str(invitation.id)})
    gallery_public_url = request.build_absolute_uri(
        reverse("galerie_publica", kwargs={"slug_or_id": slug_public})
    )

    context = {
        "sidebar_active": "galerie_foto",
        "invitation": invitation,
        "total_media": total_media,
        "total_poze": total_poze,
        "total_video": total_video,
        "total_pending": total_pending,
        "total_approved": total_approved,
        "total_contributori": total_contributori,
        "top_contributor": top_contributor,
        "storage_mb": storage_mb,
        "total_mesaje_aprobate": total_mesaje_aprobate,
        "total_mesaje_pending": total_mesaje_pending,
        "cereri_pending": cereri_pending,
        "qr_url": qr_url,
        "gallery_public_url": gallery_public_url,
        "gallery_auto_approve": invitation.gallery_auto_approve,
        "slug_public": slug_public,
        "pending_items": list(
            media_qs.filter(approved=False).order_by("created_at")[:20].values(
                "id", "original_name", "uploader_name", "media_type", "created_at"
            )
        ),
    }
    return render(request, "utilizator/statistici_galerie.html", context)


# ---------------------------------------------------------------------------
# 4.8 Download ZIP
# ---------------------------------------------------------------------------

@login_required
@require_GET
def galerie_download_zip_owner(request, pk):
    """Organizatorul descarcă toate pozele aprobate ale evenimentului ca ZIP."""
    try:
        invitation = Invitatie.objects.get(pk=pk)
    except Invitatie.DoesNotExist:
        from django.http import Http404
        raise Http404

    if not (request.user.is_staff or invitation.owner_id == request.user.id):
        from django.http import Http404
        raise Http404

    media_qs = (
        GalleryMedia.objects.filter(invitation=invitation, approved=True)
        .order_by("created_at")
    )

    slug = invitation.link_personalizat or str(invitation.id)
    filename = f"galerie-{slug}.zip"

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for media in media_qs:
            try:
                ext = (
                    media.original_name.rsplit(".", 1)[-1].lower()
                    if "." in media.original_name
                    else "jpg"
                )
                uploader = (media.uploader_name or "invitat").replace(" ", "_")[:30]
                ts = media.created_at.strftime("%Y%m%d_%H%M%S")
                arc_name = f"{ts}_{uploader}_{media.pk}.{ext}"
                with media.file.open("rb") as f:
                    zf.writestr(arc_name, f.read())
            except Exception:
                continue
    buf.seek(0)

    response = HttpResponse(buf.read(), content_type="application/zip")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


@require_GET
def galerie_download_zip_guest(request, slug_or_id: str):
    """Invitatul descarcă propriile poze (identificat prin token) ca ZIP."""
    invitation = _resolve_invitation(slug_or_id)
    if not invitation:
        from django.http import Http404
        raise Http404

    token = (request.GET.get("token") or "").strip()
    if not token:
        return JsonResponse({"error": "Token lipsă."}, status=403)

    token_obj = GalleryAccessToken.objects.filter(
        invitation=invitation, token=token, status=GalleryAccessToken.STATUS_ALLOWED
    ).first()
    if not token_obj:
        return JsonResponse({"error": "Token invalid sau acces revocat."}, status=403)

    guest_name = token_obj.guest_name or ""
    if not guest_name:
        return JsonResponse({"error": "Nu se poate identifica uploadatorul."}, status=400)

    media_qs = GalleryMedia.objects.filter(
        invitation=invitation,
        approved=True,
        uploader_name__iexact=guest_name,
    ).order_by("created_at")

    if not media_qs.exists():
        return JsonResponse({"error": "Nu ai poze uploadate în această galerie."}, status=404)

    slug = invitation.link_personalizat or str(invitation.id)
    safe_name = guest_name.replace(" ", "_")[:30]
    filename = f"pozele-mele-{slug}-{safe_name}.zip"

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for media in media_qs:
            try:
                ext = (
                    media.original_name.rsplit(".", 1)[-1].lower()
                    if "." in media.original_name
                    else "jpg"
                )
                ts = media.created_at.strftime("%Y%m%d_%H%M%S")
                arc_name = f"{ts}_{media.pk}.{ext}"
                with media.file.open("rb") as f:
                    zf.writestr(arc_name, f.read())
            except Exception:
                continue
    buf.seek(0)

    response = HttpResponse(buf.read(), content_type="application/zip")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


# ---------------------------------------------------------------------------
# 4.6 Guestbook — print / PDF
# ---------------------------------------------------------------------------

@login_required
@require_GET
def galerie_guestbook_print(request, pk):
    """Pagină printabilă a guestbook-ului (organizator → File → Print → Save as PDF)."""
    try:
        invitation = Invitatie.objects.get(pk=pk)
    except Invitatie.DoesNotExist:
        from django.http import Http404
        raise Http404

    if not (request.user.is_staff or invitation.owner_id == request.user.id):
        from django.http import Http404
        raise Http404

    mesaje = (
        GuestbookMessage.objects.filter(invitation=invitation, approved=True)
        .order_by("created_at")
    )
    context = {
        "invitation": invitation,
        "mesaje": mesaje,
        "total": mesaje.count(),
    }
    return render(request, "utilizator/guestbook_print.html", context)
