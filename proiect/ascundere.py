"""Mascarea secretelor din URL-uri în loguri și în Sentry (B92).

Codul QR al galeriei (`?cod=`) și tokenurile de acces ale invitaților (`?token=`) sunt chei de intrare:
nu trebuie să rămână în fișierele de log sau în evenimentele Sentry. nginx loghează deja doar `$uri`
(fără query string), iar gunicorn nu are access log; aici se acoperă logurile Django și Sentry.
"""
import logging
import re
from urllib.parse import parse_qsl, urlencode

PARAMETRI_SECRETI = {"cod", "token"}
MASCA = "[ascuns]"
_IN_TEXT = re.compile(r"(?i)\b(cod|token)=[^&\s\"'#]+")


def in_text(text: str) -> str:
    return _IN_TEXT.sub(lambda m: f"{m.group(1)}={MASCA}", text) if text else text


def in_query_string(qs: str) -> str:
    if not qs:
        return qs
    perechi = parse_qsl(qs, keep_blank_values=True)
    return urlencode([(k, MASCA if k.lower() in PARAMETRI_SECRETI else v) for k, v in perechi], safe="[]")


class AscundeSecrete(logging.Filter):
    """Filtru pe handler-ele de log: mesajul final, cu `cod=`/`token=` mascate."""

    def filter(self, record):
        try:
            mesaj = record.getMessage()
        except Exception:  # noqa: BLE001 — un mesaj prost formatat nu trebuie să oprească logarea
            return True
        curat = in_text(mesaj)
        if curat != mesaj:
            record.msg, record.args = curat, None
        return True


def _curata_cererea(cerere: dict) -> None:
    if isinstance(cerere.get("query_string"), str):
        cerere["query_string"] = in_query_string(cerere["query_string"])
    if isinstance(cerere.get("url"), str):
        cerere["url"] = in_text(cerere["url"])


def _curata_breadcrumbs(breadcrumbs) -> None:
    valori = breadcrumbs.get("values", []) if isinstance(breadcrumbs, dict) else breadcrumbs or []
    for crumb in valori:
        if isinstance(crumb.get("message"), str):
            crumb["message"] = in_text(crumb["message"])
        date = crumb.get("data")
        if isinstance(date, dict) and isinstance(date.get("url"), str):
            date["url"] = in_text(date["url"])


def pentru_sentry(event, _hint=None):
    """`before_send` / `before_send_transaction`: mascarea în cerere, mesaj și breadcrumbs."""
    if isinstance(event.get("request"), dict):
        _curata_cererea(event["request"])
    if isinstance(event.get("message"), str):
        event["message"] = in_text(event["message"])
    logentry = event.get("logentry")
    if isinstance(logentry, dict):
        for cheie in ("message", "formatted"):
            if isinstance(logentry.get(cheie), str):
                logentry[cheie] = in_text(logentry[cheie])
        if isinstance(logentry.get("params"), list):
            logentry["params"] = [in_text(p) if isinstance(p, str) else p for p in logentry["params"]]
    if event.get("breadcrumbs"):
        _curata_breadcrumbs(event["breadcrumbs"])
    return event
