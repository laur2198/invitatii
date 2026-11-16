"""Monitorizare: rapoartele CSP (B40, mod report-only) și /healthz/ (pasul 11)."""
import json
import logging
from urllib.parse import urlsplit

from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django_ratelimit.core import is_ratelimited

logger = logging.getLogger("core.csp")

MARIME_MAXIMA = 16 * 1024
RATA_RAPOARTE = "120/m"  # o pagină cu multe încălcări trimite câte un raport pe fiecare


def _fara_query(url: str) -> str:
    """Fără query string / fragment (pot conține tokenuri sau date personale)."""
    parti = urlsplit(str(url or ""))
    if parti.scheme in ("http", "https"):
        return f"{parti.scheme}://{parti.netloc}{parti.path}"
    return parti.scheme or str(url or "")[:40]  # „inline”, „eval”, „data” etc.


@csrf_exempt
@require_POST
def csp_raport(request):
    """Browserul trimite încălcările CSP (application/csp-report). Logăm un rezumat, fără date personale."""
    if len(request.body) > MARIME_MAXIMA:
        return HttpResponse(status=413)
    if is_ratelimited(request, group="csp-raport", key="ip", rate=RATA_RAPOARTE, increment=True):
        return HttpResponse(status=204)
    try:
        raport = json.loads(request.body.decode("utf-8")).get("csp-report", {})
    except (json.JSONDecodeError, UnicodeDecodeError, AttributeError):
        return HttpResponse(status=400)
    if not isinstance(raport, dict):
        return HttpResponse(status=400)
    logger.warning(
        "CSP încălcare: directiva=%s blocat=%s pagina=%s sursa=%s:%s",
        str(raport.get("effective-directive") or raport.get("violated-directive") or "")[:80],
        _fara_query(raport.get("blocked-uri", ""))[:200],
        urlsplit(str(raport.get("document-uri", ""))).path[:200],
        _fara_query(raport.get("source-file", ""))[:200],
        raport.get("line-number", ""),
    )
    return HttpResponse(status=204)
