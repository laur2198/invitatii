"""Staging (staging.fioriuniti.ro): niciodată indexat, accesibil doar cu parolă.

Activ doar din proiect/settings/staging.py. Excepții de la parolă: monitorizarea (/healthz/), webhook-ul
Stripe (Stripe nu poate trimite Basic Auth) și rapoartele CSP. `X-Robots-Tag: noindex` pe ORICE răspuns,
inclusiv pe cele exceptate și pe 401; robots.txt interzice tot.
"""
import base64
import binascii
import hmac

from django.conf import settings
from django.http import HttpResponse

EXCEPTATE = ("/healthz/", "/stripe/webhook/", "/csp-report/")
ROBOTI = "User-agent: *\nDisallow: /\n"


def _credentiale_corecte(antet: str) -> bool:
    tip, _, valoare = antet.partition(" ")
    if tip.lower() != "basic" or not valoare:
        return False
    try:
        utilizator, _, parola = base64.b64decode(valoare).decode("utf-8").partition(":")
    except (binascii.Error, UnicodeDecodeError):
        return False
    ok_user = hmac.compare_digest(utilizator.encode(), settings.STAGING_UTILIZATOR.encode())
    ok_parola = hmac.compare_digest(parola.encode(), settings.STAGING_PAROLA.encode())
    return ok_user and ok_parola


class ProtectieStaging:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path == "/robots.txt":
            raspuns = HttpResponse(ROBOTI, content_type="text/plain")
        elif request.path.startswith(EXCEPTATE) or _credentiale_corecte(request.META.get("HTTP_AUTHORIZATION", "")):
            raspuns = self.get_response(request)
        else:
            raspuns = HttpResponse("Acces restricționat (staging).", status=401, content_type="text/plain")
            raspuns["WWW-Authenticate"] = 'Basic realm="Fiori Uniti staging", charset="UTF-8"'
        raspuns["X-Robots-Tag"] = "noindex, nofollow, noarchive"
        return raspuns
