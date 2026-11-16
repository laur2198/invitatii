"""Sentry: erorile din producție / staging. Pornește doar dacă SENTRY_DSN e setat.

GDPR: fără date personale în Sentry —
- send_default_pii=False: fără IP-ul utilizatorului, cookie-uri, user/email;
- max_request_body_size="never": corpul cererilor (RSVP-uri, contact: nume, emailuri) nu se trimite;
- include_local_variables=False: variabilele locale din stack trace pot conține aceleași date.
"""
import sentry_sdk
from sentry_sdk.integrations.celery import CeleryIntegration
from sentry_sdk.integrations.django import DjangoIntegration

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
        traces_sample_rate=traces_sample_rate,
    )
    return True
