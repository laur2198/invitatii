"""Intrarea în galerie prin codul QR de la nuntă (B92): numele invitatului → token propriu.
Verificarea codului din URL e în `public.py` (`_intrare_cu_cod`), apelată de pagina galeriei."""
import json

from django.http import JsonResponse
from django.views.decorators.http import require_POST

from core.services import galerie_cod
from core.services.galerie_upload import curata_text
from core.services.limite import MESAJ_LIMITA, galerie_intrare_limitata
from core.services.publicare import galerie_vizibila


def _nume_din_corp(request) -> str:
    try:
        corp = json.loads(request.body.decode("utf-8") or "{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        return ""
    nume = corp.get("nume") if isinstance(corp, dict) else ""
    return curata_text(nume if isinstance(nume, str) else "", max_length=100)


@require_POST
def galerie_publica_intra_api(request, slug_or_id: str):
    """Invitatul intrat cu codul QR își scrie numele → token propriu, în cookie (nelegat de RSVP)."""
    invitatie = galerie_vizibila(request, slug_or_id)
    if not invitatie:
        return JsonResponse({"error": "Invitatia nu a fost gasita"}, status=404)
    if not galerie_cod.are_cod_in_sesiune(request, invitatie):
        return JsonResponse({"error": galerie_cod.MESAJ_COD_INVALID}, status=403)
    if galerie_intrare_limitata(request, invitatie):
        return JsonResponse({"error": MESAJ_LIMITA}, status=429)
    nume = _nume_din_corp(request)
    if not nume:
        return JsonResponse({"error": "Scrie-ți numele, ca mirii să știe de la cine sunt amintirile."},
                            status=400)
    token = galerie_cod.intra_cu_numele(request, invitatie, nume)
    raspuns = JsonResponse({"ok": True, "guest_name": token.guest_name})
    galerie_cod.seteaza_cookie(raspuns, invitatie, token)
    return raspuns
