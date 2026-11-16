"""Servicii: Cloudflare Turnstile (anti-robot) pe înregistrare, resetare parolă, contact, RSVP și
upload în galerie de la invitat.

- Fără TURNSTILE_SECRET_KEY (dev local): verificarea e sărită. În prod, `check --deploy` refuză
  configurația fără chei (core/checks.py), deci nu poate fi oprită din greșeală.
- Eșuează închis: dacă Cloudflare nu răspunde, cererea e refuzată (site-ul e oricum în spatele Cloudflare).
- Tokenul e de unică folosință: formularele JS resetează widget-ul după fiecare trimitere.
Cheile oficiale de test (https://developers.cloudflare.com/turnstile/troubleshooting/testing/):
secret 1x0000000000000000000000000000000AA trece mereu, 2x0000000000000000000000000000000AA pică mereu.
"""
import json
import logging

import requests
from django.conf import settings

from .limite import ip_client

logger = logging.getLogger(__name__)

URL_VERIFICARE = "https://challenges.cloudflare.com/turnstile/v0/siteverify"
CAMP = "cf-turnstile-response"
MESAJ = "Verificarea anti-robot nu a reușit. Reîncarcă pagina și încearcă din nou."


def token_din_cerere(request) -> str:
    token = request.POST.get(CAMP, "")
    if not token and request.content_type == "application/json":
        try:
            corp = json.loads(request.body.decode("utf-8") or "{}")
        except (json.JSONDecodeError, UnicodeDecodeError):
            return ""
        token = corp.get(CAMP, "") if isinstance(corp, dict) else ""
    return str(token or "").strip()


def turnstile_valid(request, token: str | None = None) -> bool:
    secret = getattr(settings, "TURNSTILE_SECRET_KEY", "")
    if not secret:
        return True
    token = token_din_cerere(request) if token is None else token
    if not token:
        return False
    try:
        raspuns = requests.post(URL_VERIFICARE, timeout=5, data={
            "secret": secret, "response": token, "remoteip": ip_client(request)})
        return raspuns.json().get("success") is True
    except (requests.RequestException, ValueError) as exc:
        logger.warning("Turnstile: verificarea a eșuat (%s)", type(exc).__name__)
        return False
