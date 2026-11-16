"""Servicii: sincronizează `django.contrib.sites` cu SITE_URL (B69).

allauth și Django auth construiesc linkuri și subiecte din `Site` (SITE_ID). Implicit, Django creează
„example.com”: linkurile din emailuri (resetare parolă, confirmare email) duceau acolo. După fiecare
`migrate` (deploy.sh îl rulează), Site-ul curent primește domeniul din SITE_URL.
"""
from urllib.parse import urlparse

from django.conf import settings

NUME_SITE = "Fiori Uniti"


def sincronizeaza_site(**_kwargs) -> None:
    from django.contrib.sites.models import Site
    domeniu = urlparse(settings.SITE_URL).netloc
    if domeniu:
        Site.objects.update_or_create(pk=settings.SITE_ID, defaults={"domain": domeniu, "name": NUME_SITE})
        Site.objects.clear_cache()
