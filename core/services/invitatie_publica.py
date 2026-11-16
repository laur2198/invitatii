"""Servicii: pagina publică a invitației — găsire, expirare, parolă, vizualizări, starea RSVP."""
import logging
from datetime import date
from uuid import UUID

from django.conf import settings
from django.contrib.auth.hashers import check_password, is_password_usable, make_password
from django.http import Http404

from core.models import Invitatie, InvitatieView

from . import pachete
from .galerie_acces import _build_gallery_access_url, _gallery_session_key
from .limite import hash_ip

logger = logging.getLogger(__name__)

SABLON_IMPLICIT = "nunta_minimalist.html"
SEMNE_BOT = ("bot", "crawl", "spider", "python", "curl")
PAROLA_GRESITA = "Parolă incorectă."


def gaseste_invitatia(slug_or_id: str):
    """După link personalizat, apoi după UUID. None = nu e nici una, nici alta;
    Http404 = UUID valid, dar invitație inexistentă (sau ștearsă)."""
    inv = Invitatie.objects.filter(link_personalizat=slug_or_id).first()
    if inv:
        return inv
    try:
        UUID(slug_or_id)
    except ValueError:
        return None
    inv = Invitatie.objects.filter(id=slug_or_id).first()
    if inv is None:
        raise Http404
    return inv


def e_expirata(inv) -> bool:
    return bool(inv.expiry_date and inv.expiry_date < date.today())


def _parola_e_corecta(inv, introdusa: str) -> bool:
    stocata = inv.access_password
    if is_password_usable(stocata):
        return check_password(introdusa, stocata)
    # Parolă veche în clar: compară și o re-hash-uiește imediat.
    if introdusa == stocata:
        inv.access_password = make_password(introdusa)
        inv.save(update_fields=["access_password"])
        return True
    return False


def verifica_parola(request, inv) -> tuple:
    """(deblocată, eroare). Fără parolă sau deja deblocată în sesiune → (True, None)."""
    cheie = f"inv_access_{inv.id}"
    if not inv.access_password or request.session.get(cheie, False):
        return True, None
    if request.method == "POST" and request.POST.get("_pw_check"):
        if _parola_e_corecta(inv, request.POST.get("access_password", "").strip()):
            request.session[cheie] = True
            return True, None
        return False, PAROLA_GRESITA
    return False, None


def inregistreaza_vizualizare(request, inv) -> None:
    """Vizualizare anonimizată (hash de IP), fără boți și fără proprietar; notifică prima."""
    ua = request.META.get("HTTP_USER_AGENT", "")
    e_bot = any(semn in ua.lower() for semn in SEMNE_BOT)
    e_proprietar = request.user.is_authenticated and inv.owner_id == request.user.id
    if e_bot or e_proprietar:
        return
    dispozitiv = "mobile" if "mobile" in ua.lower() else ("tablet" if "tablet" in ua.lower() else "desktop")
    prima = not InvitatieView.objects.filter(invitatie=inv).exists()
    InvitatieView.objects.create(invitatie=inv, ip_hash=hash_ip(request, sare=str(inv.pk)),
                                 device=dispozitiv)
    if prima:
        from core.notificari import notifica_prima_vizualizare
        try:
            notifica_prima_vizualizare(inv)
        except Exception:  # notificarea nu trebuie să blocheze afișarea invitației
            logger.exception("Notificarea de primă vizualizare a eșuat (invitație %s)", inv.pk)


def rsvp_inchis(inv) -> bool:
    return bool((inv.rsvp_deadline and inv.rsvp_deadline < date.today()) or not inv.rsvp_activ)


def pagina_publica(request, inv, inchis: bool) -> tuple:
    """(template, context) pentru pagina invitației."""
    slug_public = inv.link_personalizat or str(inv.id)
    token = request.session.get(_gallery_session_key(inv.id), "")
    return f"modele/{inv.sablon or SABLON_IMPLICIT}", {
        "obj": inv,
        "detalii": inv,
        "gallery_access_url": _build_gallery_access_url(request, inv, slug_public, token) if token else "",
        "is_preview": False,
        "rsvp_closed": inchis,
        "is_public": inv.is_public,
        # B12: footer-ul „Creat cu Fiori Uniti” (vine în S5) se ascunde doar pe Premium
        "afiseaza_branding": not pachete.are_functie(inv, pachete.FARA_BRANDING),
        "site_url": getattr(settings, "SITE_URL", "http://localhost:8000").rstrip("/"),
    }
