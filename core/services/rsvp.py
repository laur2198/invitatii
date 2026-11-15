"""Servicii: RSVP — interpretarea răspunsului și înregistrarea lui (cu accesul la galerie)."""
import logging

from django.contrib import messages
from django.shortcuts import redirect

from core.models import GalleryAccessToken, Raspunsuri
from core.notificari import notifica_rsvp_nou
from core.services.galerie_acces import (
    _ensure_gallery_token,
    _gallery_session_key,
    _mark_token_status,
)

logger = logging.getLogger(__name__)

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
    except Exception:  # notificarea nu trebuie să blocheze RSVP-ul
        logger.exception("Notificarea de RSVP nou a eșuat (invitație %s)", invitatie.pk)
    redirect_kwargs = redirect_kwargs or {}
    return redirect(redirect_name, **redirect_kwargs)
