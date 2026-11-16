"""Sentry: erorile din producție / staging. Pornește doar dacă SENTRY_DSN e setat.

GDPR: fără date personale în Sentry —
- send_default_pii=False: fără IP-ul utilizatorului, cookie-uri, user/email;
- max_request_body_size="never": corpul cererilor (RSVP-uri, contact: nume, emailuri) nu se trimite;
- include_local_variables=False: variabilele locale din stack trace pot conține aceleași date;
- before_send / before_send_transaction: codul QR al galeriei și tokenurile (`?cod=`, `?token=`) sunt
  mascate în URL, query string, mesaje și breadcrumbs (B92, proiect/ascundere.py).
"""
import sentry_sdk
from sentry_sdk.integrations.celery import CeleryIntegration
from sentry_sdk.integrations.django import DjangoIntegration

from proiect.ascundere import pentru_sentry

MEDII = {"prod", "staging"}


def init_sentry(dsn: str, environment: str, release: str = "", traces_sample_rate: float = 0.0) -> bool:
    if not dsn:
        return False
    if environment not in MEDII:
        raise ValueError(f"SENTRY_ENVIRONMENT trebuie să fie unul din {sorted(MEDII)}, nu {environment!r}")
    sentry_sdk.init(
        dsn=dsn,
        environment=environment,
        release=release or None,
        integrations=[DjangoIntegration(), CeleryIntegration()],
        send_default_pii=False,
        max_request_body_size="never",
        include_local_variables=False,
        before_send=pentru_sentry,
        before_send_transaction=pentru_sentry,
        traces_sample_rate=traces_sample_rate,
    )
    return True
