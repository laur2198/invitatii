"""Servicii: limitarea cererilor (rate limit) pe IP-ul real al clientului.

IP-ul real: Cloudflare → nginx. nginx acceptă `CF-Connecting-IP` doar de la IP-urile Cloudflare
(`set_real_ip_from` + `real_ip_header`) și trimite rezultatul în `X-Real-IP`, suprascriindu-l mereu
(deploy/nginx/fioriuniti.conf). Django citește doar antetul setat de nginx (`RATELIMIT_IP_META_KEY`
în prod); în dev, `REMOTE_ADDR`.

CGNAT: la operatorii mobili mulți oameni ies pe același IP, deci limitele stricte nu sunt doar pe IP:
login = IP + email (strict) și IP global (larg); RSVP = invitație + IP (generos).
Contoarele stau în cache — Redis în prod, comun tuturor worker-ilor (B25).
"""
import hashlib
import hmac

from django.conf import settings
from django_ratelimit.core import is_ratelimited

MESAJ_LIMITA = "Prea multe încercări. Încearcă din nou în câteva minute."

LOGIN_PE_CONT = "10/5m"
LOGIN_GLOBAL_IP = "100/5m"
INREGISTRARE_IP = "5/h"
RESETARE_IP = "5/h"
RESETARE_EMAIL = "3/h"
CONTACT_IP = "5/h"
RSVP_INVITATIE_IP = "30/h"
GALERIE_INTRARE_IP = "20/h"  # B92: intrarea prin QR (un token nou per nume); la nuntă, mulți pe același Wi-Fi


def ip_client(request) -> str:
    cheie = getattr(settings, "RATELIMIT_IP_META_KEY", None) or "REMOTE_ADDR"
    return (request.META.get(cheie) or request.META.get("REMOTE_ADDR") or "").strip()


def hash_ip(request, sare: str = "") -> str:
    """Pseudonim stabil pentru un IP (statistici de vizitatori unici): HMAC cu SECRET_KEY, nu SHA-256
    simplu — un IPv4 se poate inversa prin forță brută dintr-un hash fără sare (B33)."""
    mesaj = f"{sare}:{ip_client(request)}".encode()
    return hmac.new(settings.SECRET_KEY.encode(), mesaj, hashlib.sha256).hexdigest()


def _depasit(request, grup, cheie, rata) -> bool:
    return is_ratelimited(request, group=grup, key=lambda _g, _r: cheie, rate=rata, increment=True)


def login_limitat(request, email: str) -> bool:
    ip = ip_client(request)
    pe_cont = _depasit(request, "login-cont", f"{ip}:{(email or '').strip().lower()}", LOGIN_PE_CONT)
    global_ip = _depasit(request, "login-ip", ip, LOGIN_GLOBAL_IP)
    return pe_cont or global_ip


def inregistrare_limitata(request) -> bool:
    return _depasit(request, "inregistrare", ip_client(request), INREGISTRARE_IP)


def resetare_limitata(request, email: str) -> bool:
    pe_ip = _depasit(request, "resetare-ip", ip_client(request), RESETARE_IP)
    pe_email = _depasit(request, "resetare-email", (email or "").strip().lower(), RESETARE_EMAIL)
    return pe_ip or pe_email


def contact_limitat(request) -> bool:
    return _depasit(request, "contact", ip_client(request), CONTACT_IP)


def rsvp_limitat(request, invitatie) -> bool:
    return _depasit(request, "rsvp", f"{invitatie.pk}:{ip_client(request)}", RSVP_INVITATIE_IP)


def galerie_intrare_limitata(request, invitatie) -> bool:
    return _depasit(request, "galerie-intrare", f"{invitatie.pk}:{ip_client(request)}", GALERIE_INTRARE_IP)
