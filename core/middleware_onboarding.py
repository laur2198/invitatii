"""B46 / S4: un cont care n-a făcut onboarding și nu are acces la nicio invitație ajunge la onboarding
când deschide o pagină de organizare (altfel acele pagini dau 404 sau sunt goale).

Doar paginile de organizare (prefixele de mai jos) — paginile publice, contul (setări, ștergere, export
GDPR), plățile, login-ul social și acceptarea unei colaborări rămân accesibile.
Rezultatul „nu mai e nevoie” se ține în sesiune: o singură verificare în DB pe sesiune.
"""
from django.shortcuts import redirect

from core.services.onboarding import are_nevoie_de_onboarding

PREFIXE_ORGANIZARE = (
    "/dashboard/", "/invitatie/", "/catalog/aplica/", "/raspunsuri/", "/grupuri/", "/whatsapp/",
    "/galerie/", "/mese/", "/buget/", "/checklist/", "/timeline/", "/colaboratori/", "/raport/", "/stats/",
    "/sondaje/", "/wishlist/", "/transport/", "/playlist/", "/ecard/", "/dar-digital/", "/etichete/",
)
EXCEPTII = ("/colaboratori/accepta/",)  # un naș care acceptă invitația de colaborare nu face onboarding
CHEIE_SESIUNE = "onboarding_ok"


def _e_pagina_de_organizare(cale: str) -> bool:
    return cale.startswith(PREFIXE_ORGANIZARE) and not cale.startswith(EXCEPTII)


class OnboardingMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if (
            request.user.is_authenticated
            and not request.session.get(CHEIE_SESIUNE)
            and _e_pagina_de_organizare(request.path)
        ):
            if are_nevoie_de_onboarding(request.user):
                return redirect("onboarding")
            request.session[CHEIE_SESIUNE] = True
        return self.get_response(request)
