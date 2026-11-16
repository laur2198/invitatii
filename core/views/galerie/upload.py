"""Upload în galerie: organizator și invitați."""
from django.contrib.auth.decorators import login_required
from django.core.serializers.json import DjangoJSONEncoder
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from core.notificari import notifica_foto_noua
from core.services.acces import _resolve_invitation
from core.services.galerie_cod import MESAJ_INCARCARI_OPRITE
from core.services.galerie_upload import (
    curata_text,
    eroare_cerere,
    fisiere_din_cerere,
    salveaza_fisiere,
    token_invitat,
)
from core.services.pachete import GALERIE
from core.services.publicare import galerie_vizibila
from core.services.turnstile import MESAJ as MESAJ_TURNSTILE
from core.services.turnstile import turnstile_valid
from core.services.utilizator import nume_afisat
from core.views.pachet_necesar import lipseste


def _e_organizator(request, invitation) -> bool:
    return request.user.is_authenticated and (request.user.is_staff or invitation.owner_id == request.user.id)


def _texte_invitat(request, token) -> tuple:
    """(numele celui care încarcă, descrierea) — curățate; numele implicit vine din token."""
    nume = curata_text(request.POST.get("uploader_name") or token.guest_name or "")
    return nume, curata_text(request.POST.get("caption") or "", max_length=255)


def _raspuns(elemente, erori):
    """200 dacă s-a salvat ceva, altfel 400; erorile pe fișier sunt incluse când există."""
    payload = {"items": elemente}
    if erori:
        payload["errors"] = erori
    return JsonResponse(payload, status=200 if elemente else 400, encoder=DjangoJSONEncoder)


@login_required
@require_POST
def galerie_publica_upload_api(request, slug_or_id: str):
    """Organizatorul (sau staff) încarcă fișiere; aprobarea rămâne cea implicită a modelului."""
    invitation = _resolve_invitation(slug_or_id)
    if not invitation:
        return JsonResponse({"error": "Invitatia nu a fost gasita"}, status=404)
    if not _e_organizator(request, invitation):
        return JsonResponse({"error": "Nu ai voie sa faci aceasta actiune"}, status=403)
    blocat = lipseste(request, invitation, GALERIE)  # B12
    if blocat:
        return blocat

    fisiere = fisiere_din_cerere(request)
    eroare = eroare_cerere(fisiere, invitation, verifica_limita_galeriei=False)
    if eroare:
        return JsonResponse({"error": eroare}, status=400)

    elemente, erori = salveaza_fisiere(fisiere, invitation, owner=request.user)
    if elemente:
        notifica_foto_noua(invitation, nume_afisat(request.user))
    return _raspuns(elemente, erori)


@require_POST
def galerie_publica_guest_upload_api(request, slug_or_id: str):
    """Invitatul încarcă fișiere cu tokenul de acces (din sesiune, JSON sau formular)."""
    invitation = galerie_vizibila(request, slug_or_id)
    if not invitation:
        return JsonResponse({"error": "Invitatia nu a fost gasita"}, status=404)
    if _e_organizator(request, invitation):
        return JsonResponse({"error": "Foloseste endpoint-ul de upload owner."}, status=400)

    if invitation.galerie_incarcari_oprite:  # B92: oprite de organizator; galeria rămâne vizibilă
        return JsonResponse({"error": MESAJ_INCARCARI_OPRITE}, status=403)
    token = token_invitat(request, invitation)
    if not token or not token.allow_upload:
        return JsonResponse({"error": "Nu ai permisiunea să încarci fișiere."}, status=403)
    if not turnstile_valid(request):
        return JsonResponse({"error": MESAJ_TURNSTILE}, status=400)

    fisiere = fisiere_din_cerere(request)
    eroare = eroare_cerere(fisiere, invitation, verifica_limita_galeriei=True)
    if eroare:
        return JsonResponse({"error": eroare}, status=400)

    uploader, descriere = _texte_invitat(request, token)
    elemente, erori = salveaza_fisiere(
        fisiere, invitation, owner=invitation.owner, uploader_name=uploader,
        caption=descriere, approved=invitation.gallery_auto_approve, token=token,
    )
    if elemente:
        notifica_foto_noua(invitation, uploader or "Invitat")
    return _raspuns(elemente, erori)
