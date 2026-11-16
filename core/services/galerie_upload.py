"""Servicii: upload în galerie — validarea cererii și a fiecărui fișier, salvarea, curățarea textelor."""
import json
import re

from django.utils.html import strip_tags

from core.models import GalleryAccessToken, GalleryMedia
from core.services import pachete
from core.tasks import proceseaza_media, programeaza

from .galerie import (
    GALLERY_ALLOWED_TYPES,
    GALLERY_ALLOWED_VIDEO_TYPES,
    GALLERY_MAX_FILE_SIZE,
    GALLERY_MAX_FILES_PER_REQUEST,
    GALLERY_MAX_MEDIA_PER_INVITATION,
    _serialize_gallery_media,
)
from .galerie_acces import _gallery_session_key
from .pastrare_galerie import galerie_expirata

MESAJ_EXPIRATA = "Galeria acestui eveniment a expirat (se păstrează 12 luni de la nuntă)."

# Caractere de control (null bytes etc.) — eliminate din textele introduse de invitați.
_SAFE_TEXT_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def curata_text(valoare: str, max_length: int = 150) -> str:
    """Fără HTML și caractere de control, tăiat la lungimea maximă."""
    return _SAFE_TEXT_RE.sub("", strip_tags(valoare)).strip()[:max_length]


def fisiere_din_cerere(request) -> list:
    return request.FILES.getlist("files") or request.FILES.getlist("file")


def token_invitat(request, invitation):
    """Tokenul de acces al invitatului: din sesiune, din corpul JSON sau din formular.
    Corpul e citit ca JSON doar la application/json (B55: la multipart dădea RawPostDataException)."""
    token = request.session.get(_gallery_session_key(invitation.id), "")
    if not token and request.content_type == "application/json":
        try:
            token = str(json.loads(request.body.decode("utf-8") or "{}").get("token") or "").strip()
        except (json.JSONDecodeError, UnicodeDecodeError, AttributeError):
            token = ""
    token = token or (request.POST.get("token") or "").strip()
    if not token:
        return None
    return GalleryAccessToken.objects.filter(
        invitation=invitation, token=token, status=GalleryAccessToken.STATUS_ALLOWED
    ).first()


def eroare_cerere(fisiere, invitation, verifica_limita_galeriei: bool):
    """Mesajul de eroare pentru cererea întreagă (fără fișiere, prea multe, galerie plină) sau None."""
    if not fisiere:
        return "Nu ai selectat fisiere."
    if galerie_expirata(invitation):
        return MESAJ_EXPIRATA
    if len(fisiere) > GALLERY_MAX_FILES_PER_REQUEST:
        return f"Se pot incarca cel mult {GALLERY_MAX_FILES_PER_REQUEST} fisiere simultan."
    if verifica_limita_galeriei and (
        GalleryMedia.toate.filter(invitation=invitation).exclude(stare=GalleryMedia.STARE_RESPINS).count()
        >= GALLERY_MAX_MEDIA_PER_INVITATION
    ):
        return "Galeria a atins limita maximă de fișiere."
    # B12: spațiul inclus în pachet (Premium / add-on Galerie: 50 GB), pentru organizator și invitați
    if sum(getattr(f, "size", 0) or 0 for f in fisiere) > pachete.spatiu_galerie_ramas(invitation):
        return "Galeria a atins spațiul inclus în pachet."
    return None


def _eroare_fisier(fisier):
    if (getattr(fisier, "size", 0) or 0) > GALLERY_MAX_FILE_SIZE:
        return f"{fisier.name}: fisierul depaseste limita de {GALLERY_MAX_FILE_SIZE // (1024 * 1024)} MB."
    tip = (fisier.content_type or "").lower()
    if tip not in GALLERY_ALLOWED_TYPES:
        return f"{fisier.name}: format neacceptat ({tip or 'necunoscut'})."
    return None


def salveaza_fisiere(fisiere, invitation, *, owner, uploader_name="", caption="", approved=None, token=None):
    """Salvează fișierele valide; întoarce (elemente serializate, erori pe fișier).
    `token` = tokenul invitatului care încarcă (B61: „pozele mele” se aleg după el)."""
    elemente, erori = [], []
    for fisier in fisiere:
        eroare = _eroare_fisier(fisier)
        if eroare:
            erori.append(eroare)
            continue
        tip = (fisier.content_type or "").lower()
        extra = {} if approved is None else {"approved": approved}
        media = GalleryMedia.toate.create(
            invitation=invitation, owner=owner, file=fisier, original_name=(fisier.name or "")[:255],
            media_type=GalleryMedia.TYPE_VIDEO if tip in GALLERY_ALLOWED_VIDEO_TYPES else GalleryMedia.TYPE_PHOTO,
            caption=caption, size=getattr(fisier, "size", 0) or 0, uploader_name=uploader_name,
            access_token=token, stare=GalleryMedia.STARE_PROCESARE, **extra,
        )
        # S8: originalul rămâne neatins; validarea după conținut (B56) și varianta web, în fundal (după commit)
        programeaza(proceseaza_media, media.pk)
        elemente.append(_serialize_gallery_media(media, invitation))
    return elemente, erori
