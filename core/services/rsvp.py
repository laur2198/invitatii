"""Servicii: RSVP — interpretarea răspunsului și înregistrarea lui (cu accesul la galerie)."""
import logging

from django.contrib import messages
from django.shortcuts import redirect

from core.models import GalleryAccessToken, Raspunsuri
from core.notificari import notifica_limita_invitati, notifica_rsvp_nou
from core.services import pachete
from core.services.galerie_acces import (
    _ensure_gallery_token,
    _gallery_session_key,
    _mark_token_status,
)
from core.services.limite import MESAJ_LIMITA, rsvp_limitat
from core.services.turnstile import MESAJ as MESAJ_TURNSTILE
from core.services.turnstile import turnstile_valid
from core.tasks import email_rsvp_nou, programeaza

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


RASPUNSURI_VALIDE = {Raspunsuri.RASPUNS_DA, Raspunsuri.RASPUNS_NU, Raspunsuri.RASPUNS_POATE}
CAMPURI_TEXT = ("nume", "prenume", "email", "mesaj", "meniu", "alergii")


def _raspuns_din_cerere(post):
    """da / nu / poate; acceptă și vechiul câmp boolean „confirmare”. None dacă lipsește."""
    raspuns = (post.get("raspuns") or "").strip().lower()
    if raspuns in RASPUNSURI_VALIDE:
        return raspuns
    legacy = _parse_confirmare(post.get("confirmare"))
    if legacy is None:
        return None
    return Raspunsuri.RASPUNS_DA if legacy else Raspunsuri.RASPUNS_NU


def _date_din_cerere(post) -> dict:
    date = {camp: (post.get(camp) or "").strip() for camp in CAMPURI_TEXT}
    date["numar_persoane"] = _parse_positive_int((post.get("numar_persoane") or "1").strip(), default=1)
    return date


def _erori(raspuns, date) -> list:
    erori = []
    if raspuns is None:
        erori.append("Alege dacă poți veni.")
    if not date["prenume"]:
        erori.append("Completează prenumele.")
    if not date["nume"]:
        erori.append("Completează numele.")
    return erori


def _acorda_acces_galerie(request, invitatie, raspuns):
    din_sesiune = request.session.get(_gallery_session_key(invitatie.id))
    existent = GalleryAccessToken.objects.filter(invitation=invitatie, token=din_sesiune).first() \
        if din_sesiune else None
    token = _ensure_gallery_token(invitatie, raspuns, allow_upload=False, din_sesiune=existent)
    if token:
        request.session[_gallery_session_key(invitatie.id)] = token.token
        request.session.modified = True


def _retrage_acces_galerie(request, invitatie, raspuns):
    """La „nu”/„poate”: tokenul răspunsului și cel din sesiune (dacă e altul) trec pe RSVP_NO."""
    cheie = _gallery_session_key(invitatie.id)
    token = _mark_token_status(invitatie, raspuns, GalleryAccessToken.STATUS_RSVP_NO)
    din_sesiune = request.session.get(cheie)
    if din_sesiune and (not token or token.token != din_sesiune):
        altul = GalleryAccessToken.objects.filter(invitation=invitatie, token=din_sesiune).first()
        if altul:
            altul.status = GalleryAccessToken.STATUS_RSVP_NO
            altul.allow_upload = False
            altul.save(update_fields=["status", "allow_upload", "updated_at"])
    if cheie in request.session:
        del request.session[cheie]
        request.session.modified = True


def _notifica(invitatie, raspuns):
    try:
        notifica_rsvp_nou(invitatie, raspuns)
    except Exception:  # notificarea nu trebuie să blocheze RSVP-ul
        logger.exception("Notificarea de RSVP nou a eșuat (invitație %s)", invitatie.pk)
    programeaza(email_rsvp_nou, raspuns.pk)  # email către organizator, în fundal


MESAJ_LISTA_COMPLETA = "Lista de confirmări a acestei invitații e completă. Contactați direct mirii."


def _plafon_atins(invitatie, persoane: int) -> bool:
    """Plafonul anti-abuz (MAX_INVITATI), strict și la RSVP (decizie 2026-11-16): confirmarea care l-ar depăși
    nu se salvează; organizatorul e anunțat o singură dată. Refuzurile și „poate” nu sunt afectate."""
    if not pachete.peste_plafon_invitati(invitatie, in_plus=persoane):
        return False
    try:
        notifica_limita_invitati(invitatie, pachete.MAX_INVITATI)
    except Exception:  # anunțul nu trebuie să transforme refuzul într-o eroare
        logger.exception("Anunțul de plafon atins a eșuat (invitație %s)", invitatie.pk)
    return True


def _process_rsvp_submission(request, invitatie, redirect_name, redirect_kwargs=None):
    """Salvează RSVP-ul din POST; None dacă nu e POST sau datele sunt invalide (erorile în messages)."""
    if request.method != "POST":
        return None
    if rsvp_limitat(request, invitatie):  # 30/oră pe invitație + IP (generos: o familie pe același Wi-Fi)
        messages.error(request, MESAJ_LIMITA)
        return None
    if not turnstile_valid(request):
        messages.error(request, MESAJ_TURNSTILE)
        return None
    raspuns_ales = _raspuns_din_cerere(request.POST)
    date = _date_din_cerere(request.POST)
    erori = _erori(raspuns_ales, date)
    if erori:
        for eroare in erori:
            messages.error(request, eroare)
        return None

    confirmare = raspuns_ales == Raspunsuri.RASPUNS_DA
    if confirmare and _plafon_atins(invitatie, date["numar_persoane"]):
        messages.error(request, MESAJ_LISTA_COMPLETA)
        return None
    raspuns = Raspunsuri.objects.create(invitatie=invitatie, confirmare=confirmare, raspuns=raspuns_ales, **date)
    if confirmare:
        if pachete.are_functie(invitatie, pachete.GALERIE):  # B12: fără galerie în pachet, fără link de galerie
            _acorda_acces_galerie(request, invitatie, raspuns)
    else:
        _retrage_acces_galerie(request, invitatie, raspuns)
    messages.success(request, "Multumim! Ti-am inregistrat raspunsul.")
    _notifica(invitatie, raspuns)
    return redirect(redirect_name, **(redirect_kwargs or {}))
