"""Galeria pentru invitați: pagina publică, accesul cu token, mesajul, lista de media."""
import json

from django.contrib.auth.decorators import login_required
from django.core.serializers.json import DjangoJSONEncoder
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST

from core.models import GalleryAccessToken
from core.services import galerie_cod
from core.services.acces import _resolve_invitation
from core.services.galerie import _get_gallery_media_page
from core.services.galerie_acces import (
    ACCESS_STATE_ALLOWED,
    ACCESS_STATE_INVALID,
    ACCESS_STATE_MISSING_TOKEN,
    ACCESS_STATE_NEEDS_NAME,
    ACCESS_STATE_NOT_PRESENT,
    ACCESS_STATE_RSVP_NO,
)
from core.services.galerie_publica import context_galerie_publica, e_organizator, galerie_deblocata
from core.services.publicare import galerie_vizibila
from core.services.rsvp import _parse_positive_int
from core.views.decoratori import noindex


def _intrare_cu_cod(request, invitatie, slug_or_id: str, cod: str):
    """GET /galerie-publica/<slug>/?cod=… — cod valid: reținut în sesiune, apoi redirect la URL-ul
    fără cod (nu rămâne în istoric și nu pleacă în Referer). Cod greșit sau vechi: refuz prietenos."""
    if not galerie_cod.cod_valid(invitatie, cod):
        return render(request, "public/galerie_cod_invalid.html",
                      {"mesaj": galerie_cod.MESAJ_COD_INVALID, "invitatie": invitatie}, status=403)
    galerie_cod.retine_cod(request, invitatie)
    return redirect("galerie_publica", slug_or_id=slug_or_id)


@noindex
@ensure_csrf_cookie  # B89: JS-ul galeriei trimite POST-uri (acces, guestbook, upload) cu X-CSRFToken din cookie
def galerie_publica_viewer(request, slug_or_id: str):
    invitatie = galerie_vizibila(request, slug_or_id)
    if not invitatie:
        return render(request, "404.html", status=404)
    if "cod" in request.GET:  # B92: QR-ul de la nuntă
        return _intrare_cu_cod(request, invitatie, slug_or_id, request.GET["cod"])
    if not galerie_deblocata(request, invitatie):
        # Parola se introduce pe pagina invitației; după deblocare galeria e accesibilă.
        return redirect("inv_publica", slug_or_id=slug_or_id)
    return render(request, "public/gallery_public.html", context_galerie_publica(request, invitatie))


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


# Starea tokenului → starea accesului întoarsă JS-ului; orice altceva (inclusiv REVOKED) = INVALID.
STARE_ACCES = {
    GalleryAccessToken.STATUS_ALLOWED: ACCESS_STATE_ALLOWED,
    GalleryAccessToken.STATUS_RSVP_NO: ACCESS_STATE_RSVP_NO,
    GalleryAccessToken.STATUS_NOT_PRESENT: ACCESS_STATE_NOT_PRESENT,
}


def _stare(status, guest_name="", can_upload=False, has_token=False):
    return JsonResponse({"status": status, "guest_name": guest_name, "can_upload": can_upload,
                         "has_token": has_token})


def _token_din_corp(request) -> str:
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return ""
    token = payload.get("token") if isinstance(payload, dict) else ""
    return (token or "").strip() if isinstance(token, str) else ""


@require_POST
def galerie_publica_access_api(request, slug_or_id: str):
    invitation = galerie_vizibila(request, slug_or_id)
    if not invitation:
        return JsonResponse({"error": "Invitatia nu a fost gasita"}, status=404)
    if e_organizator(request, invitation):  # acces direct, inclusiv în preview
        return _stare(ACCESS_STATE_ALLOWED, can_upload=True)

    token_obj = _token_cerere(request, invitation)
    if token_obj is None:
        if _token_din_corp(request):
            return _stare(ACCESS_STATE_INVALID)
        # B92: intrat cu codul QR, încă fără nume → JS-ul cere numele
        return _stare(ACCESS_STATE_NEEDS_NAME if galerie_cod.are_cod_in_sesiune(request, invitation)
                      else ACCESS_STATE_MISSING_TOKEN)

    stare = STARE_ACCES.get(token_obj.status, ACCESS_STATE_INVALID)
    if stare == ACCESS_STATE_ALLOWED:
        token_obj.last_used_at = timezone.now()
        token_obj.save(update_fields=["last_used_at"])
    permis = stare == ACCESS_STATE_ALLOWED
    return _stare(stare, token_obj.guest_name or "", permis and galerie_cod.poate_incarca(invitation, token_obj),
                  has_token=permis)


def _token_cerere(request, invitation):
    """Tokenul din corp (linkul din invitație), altfel cel din browser (QR → cookie, RSVP → sesiune)."""
    din_corp = _token_din_corp(request)
    if din_corp:
        return GalleryAccessToken.objects.filter(invitation=invitation, token=din_corp).first()
    return galerie_cod.token_permis(invitation, galerie_cod.tokenuri_din_browser(request, invitation))


@require_GET
def galerie_publica_media_api(request, slug_or_id: str):
    invitation = galerie_vizibila(request, slug_or_id)
    if not invitation:
        return JsonResponse({"error": "Invitatia nu a fost gasita"}, status=404)

    if not galerie_deblocata(request, invitation):  # parola se verifică în invitatie_publica_by_slug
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
