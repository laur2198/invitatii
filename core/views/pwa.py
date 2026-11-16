"""PWA: service worker-ul, servit de la rădăcină (/sw.js), ca să poată acoperi tot site-ul (scope „/”)."""
from functools import lru_cache

from django.contrib.staticfiles import finders
from django.http import HttpResponse
from django.views.decorators.http import require_GET


@lru_cache(maxsize=1)
def _continut() -> str:
    with open(finders.find("pwa/sw.js"), encoding="utf-8") as fisier:
        return fisier.read()


@require_GET
def service_worker(request):
    raspuns = HttpResponse(_continut(), content_type="application/javascript; charset=utf-8")
    raspuns["Service-Worker-Allowed"] = "/"
    raspuns["Cache-Control"] = "no-cache"  # browserul verifică la fiecare încărcare dacă worker-ul s-a schimbat
    return raspuns
