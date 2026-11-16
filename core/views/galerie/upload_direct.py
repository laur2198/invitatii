"""Upload direct în R2 (S8): inițiere → PUT-uri din browser direct în R2 → confirmare (services/galerie_direct.py).

Aceleași drepturi ca upload-ul prin server (views/galerie/upload.py): organizatorul (sau staff) cu galeria în
pachet; invitatul cu token de acces cu drept de upload și Turnstile (la inițiere — o dată pe lot).
Confirmarea și anularea ating doar fișierele în curs ale aceluiași autor.
"""
import json

from django.core.serializers.json import DjangoJSONEncoder
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from core.notificari import notifica_foto_noua
from core.services import galerie_direct
from core.services.acces import _resolve_invitation
from core.services.galerie_cod import MESAJ_INCARCARI_OPRITE
from core.services.galerie_upload import curata_text, token_invitat
from core.services.pachete import GALERIE
from core.services.publicare import galerie_vizibila
from core.services.turnstile import MESAJ as MESAJ_TURNSTILE
from core.services.turnstile import turnstile_valid
from core.services.utilizator import nume_afisat
from core.views.pachet_necesar import lipseste

from .upload import _e_organizator


def _corp(request) -> dict:
    try:
        corp = json.loads(request.body.decode("utf-8") or "{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        return {}
    return corp if isinstance(corp, dict) else {}


def _eroare(mesaj, status=400):
    return JsonResponse({"error": mesaj}, status=status)


def _autor(request, slug_or_id, corp, initiere: bool):
    """(invitația, autorul) sau (None, răspunsul de eroare)."""
    if not galerie_direct.activ():
        return None, _eroare("Încărcarea directă nu e disponibilă.", 404)
    invitatie = _resolve_invitation(slug_or_id)
    if invitatie and _e_organizator(request, invitatie):
        blocat = lipseste(request, invitatie, GALERIE)  # B12
        if blocat:
            return None, blocat
        return invitatie, galerie_direct.Autor(owner=request.user, verifica_numarul=False)
    invitatie = galerie_vizibila(request, slug_or_id)
    if not invitatie:
        return None, _eroare("Invitatia nu a fost gasita", 404)
    if initiere and invitatie.galerie_incarcari_oprite:  # B92: un lot deja urcat în R2 se poate confirma
        return None, _eroare(MESAJ_INCARCARI_OPRITE, 403)
    token = token_invitat(request, invitatie)
    if not token or not token.allow_upload:
        return None, _eroare("Nu ai permisiunea să încarci fișiere.", 403)
    if initiere and not turnstile_valid(request):
        return None, _eroare(MESAJ_TURNSTILE)
    nume = curata_text(str(corp.get("uploader_name") or token.guest_name or ""))
    return invitatie, galerie_direct.Autor(
        owner=invitatie.owner, token=token, uploader_name=nume,
        caption=curata_text(str(corp.get("caption") or ""), max_length=255),
        approved=invitatie.gallery_auto_approve,
    )


@require_POST
def galerie_upload_direct_init_api(request, slug_or_id: str):
    """Rezervă fișierele și întoarce URL-urile semnate. Corp: {files: [{name, type, size}], uploader_name, …}."""
    corp = _corp(request)
    invitatie, autor = _autor(request, slug_or_id, corp, initiere=True)
    if invitatie is None:
        return autor
    try:
        instructiuni, erori = galerie_direct.initiaza(invitatie, corp.get("files"), autor)
    except galerie_direct.Refuz as refuz:
        return _eroare(str(refuz))
    payload = {"items": instructiuni, **({"errors": erori} if erori else {})}
    return JsonResponse(payload, status=200 if instructiuni else 400)


@require_POST
def galerie_upload_direct_confirma_api(request, slug_or_id: str):
    """Fișierele au ajuns în R2. Corp: {items: [{id, parts?: [{PartNumber, ETag}]}]}."""
    corp = _corp(request)
    invitatie, autor = _autor(request, slug_or_id, corp, initiere=False)
    if invitatie is None:
        return autor
    cereri = [c for c in corp.get("items") or [] if isinstance(c, dict)]
    parti = {c.get("id"): c.get("parts") for c in cereri}
    elemente, erori = [], []
    try:
        for media in galerie_direct.ale_autorului(invitatie, autor, list(parti)):
            element, eroare = galerie_direct.confirma(media, parti.get(media.pk))
            (erori.append(eroare) if eroare else elemente.append(element))
    except galerie_direct.Refuz as refuz:
        erori.append(str(refuz))
    if elemente:
        notifica_foto_noua(invitatie, autor.uploader_name or ("Invitat" if autor.token else nume_afisat(request.user)))
    payload = {"items": elemente, **({"errors": erori} if erori else {})}
    return JsonResponse(payload, status=200 if elemente else 400, encoder=DjangoJSONEncoder)


@require_POST
def galerie_upload_direct_anuleaza_api(request, slug_or_id: str):
    """Browserul renunță (eroare de rețea, fișier scos din listă): eliberează cota imediat. Corp: {ids: [...]}."""
    corp = _corp(request)
    invitatie, autor = _autor(request, slug_or_id, corp, initiere=False)
    if invitatie is None:
        return autor
    media = galerie_direct.ale_autorului(invitatie, autor, corp.get("ids"))
    try:
        for m in media:
            galerie_direct.anuleaza(m)
    except galerie_direct.EROARE_STOCARE:  # rămân „incarcare”; le curăță jobul zilnic
        return _eroare(galerie_direct.MESAJ_STOCARE, 503)
    return JsonResponse({"anulate": len(media)})
