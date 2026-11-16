"""Servicii: publicarea invitației — cine o vede și când poate fi publicată.

- Publicată (`publicata_la` setat): pagina invitației, RSVP-ul și galeria sunt publice.
- Nepublicată: 404 pentru oricine din afara echipei; owner-ul, colaboratorii acceptați și staff-ul văd
  o previzualizare (banner + RSVP dezactivat, ca să nu se creeze răspunsuri false).
- Doar owner-ul publică sau retrage publicarea (plățile și pachetele țin de el).
- Publicarea cere pachet plătit și un șablon permis de pachet (`services/pachete.py`) + email confirmat.
"""
from django.utils import timezone

from core.services import pachete
from core.services.acces import _resolve_invitation, user_can_access_event
from core.services.verificare_email import poate_publica as email_permite_publicarea

MOTIV_DOAR_OWNER = "Doar proprietarul invitației o poate publica."
MOTIV_EMAIL = "Confirmă-ți adresa de email înainte de publicare."


def e_echipa(user, invitatie) -> bool:
    """Owner, colaborator acceptat sau staff."""
    if not (user and user.is_authenticated):
        return False
    return user.is_staff or user_can_access_event(user, invitatie)


def vizibila(request, invitatie) -> bool:
    return invitatie.e_publicata or e_echipa(request.user, invitatie)


def e_previzualizare(request, invitatie) -> bool:
    """Echipa se uită la o invitație încă nepublicată."""
    return not invitatie.e_publicata and e_echipa(request.user, invitatie)


def invitatie_vizibila(request, slug_or_id: str):
    """Ca `_resolve_invitation`, dar o invitație nepublicată „nu există” pentru cine nu e în echipă."""
    invitatie = _resolve_invitation(slug_or_id)
    if invitatie is None or not vizibila(request, invitatie):
        return None
    return invitatie


def galerie_vizibila(request, slug_or_id: str):
    """Invitația, dacă e vizibilă ȘI are galerie în pachet (altfel galeria „nu există” pentru invitați)."""
    invitatie = invitatie_vizibila(request, slug_or_id)
    if invitatie is None or not pachete.are_functie(invitatie, pachete.GALERIE):
        return None
    return invitatie


def motive_blocare(user, invitatie) -> list[str]:
    """De ce nu se poate publica încă (listă goală = se poate)."""
    if invitatie.owner_id != user.id:
        return [MOTIV_DOAR_OWNER]
    motive = pachete.motive_publicare(invitatie)  # B12: pachet plătit, șablon permis de pachet
    if not email_permite_publicarea(user):
        motive.append(MOTIV_EMAIL)
    return motive


def publica(user, invitatie) -> list[str]:
    """Publică dacă se poate; întoarce motivele de blocare (goală = publicată)."""
    motive = motive_blocare(user, invitatie)
    if not motive and not invitatie.e_publicata:
        invitatie.publicata_la = timezone.now()
        invitatie.save(update_fields=["publicata_la"])
    return motive


def retrage(user, invitatie) -> bool:
    """Retrage publicarea (doar owner-ul). Răspunsurile și galeria rămân, doar nu mai sunt publice."""
    if invitatie.owner_id != user.id:
        return False
    if invitatie.e_publicata:
        invitatie.publicata_la = None
        invitatie.save(update_fields=["publicata_la"])
    return True
