"""Răspunsul pentru o funcție care nu e în pachetul invitației (B12): pagină sau JSON, status 402."""
from django.http import JsonResponse
from django.shortcuts import render
from django.urls import reverse

from core.services.pachete import PACHET_MINIM, are_functie, mesaj_pachet_necesar


def _vrea_json(request) -> bool:
    return (
        "application/json" in request.headers.get("Accept", "")
        or request.content_type == "application/json"
        or request.headers.get("X-Requested-With") == "XMLHttpRequest"
        or "/api/" in request.path
    )


def pachet_necesar(request, invitatie, functie: str):
    mesaj = mesaj_pachet_necesar(functie)
    if _vrea_json(request):
        return JsonResponse({"error": mesaj, "pachet_necesar": functie}, status=402)
    return render(request, "pachete/necesar.html", {
        "invitation": invitatie,
        "mesaj": mesaj,
        "pachet_minim": PACHET_MINIM[functie],
        "url_preturi": f"{reverse('preturi')}?inv={invitatie.id}",
    }, status=402)


def lipseste(request, invitatie, functie: str):
    """None dacă invitația are funcția; altfel răspunsul 402 de întors din view."""
    if are_functie(invitatie, functie):
        return None
    return pachet_necesar(request, invitatie, functie)
