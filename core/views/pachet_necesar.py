"""Răspunsul pentru o funcție care nu e în pachetul invitației (B12): pagină sau JSON, status 402."""
from django.http import JsonResponse
from django.shortcuts import render
from django.urls import reverse

from core.services import oferte
from core.services.pachete import GALERIE, PACHET_MINIM, are_functie, mesaj_pachet_necesar


def _vrea_json(request) -> bool:
    return (
        "application/json" in request.headers.get("Accept", "")
        or request.content_type == "application/json"
        or request.headers.get("X-Requested-With") == "XMLHttpRequest"
        or "/api/" in request.path
    )


def pachet_necesar(request, invitatie, functie: str):
    mesaj = mesaj_pachet_necesar(functie)
    # Galeria: oferta potrivită pachetului — add-on pe Esențial, upgrade la Premium pe Gratuit / Complet
    oferta = oferte.oferta_galerie(invitatie) if functie == GALERIE else None
    if _vrea_json(request):
        return JsonResponse({"error": mesaj, "pachet_necesar": functie,
                             "oferta": oferta.eticheta if oferta else ""}, status=402)
    return render(request, "pachete/necesar.html", {
        "invitation": invitatie,
        "mesaj": mesaj,
        "pachet_minim": PACHET_MINIM[functie],
        "oferta": oferta,
        "poate_plati": invitatie.owner_id == request.user.id,
        "url_preturi": f"{reverse('preturi')}?inv={invitatie.id}",
    }, status=402)


def lipseste(request, invitatie, functie: str):
    """None dacă invitația are funcția; altfel răspunsul 402 de întors din view."""
    if are_functie(invitatie, functie):
        return None
    return pachet_necesar(request, invitatie, functie)
