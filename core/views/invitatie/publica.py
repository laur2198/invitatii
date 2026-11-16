"""Pagina publică a invitației (parolă, vizualizări, RSVP)."""
from django.contrib import messages
from django.shortcuts import redirect, render
from django.views.decorators.clickjacking import xframe_options_sameorigin

from core.services.invitatie_publica import (
    e_expirata,
    gaseste_invitatia,
    inregistreaza_vizualizare,
    pagina_publica,
    rsvp_inchis,
    verifica_parola,
)
from core.services.publicare import e_previzualizare, vizibila
from core.services.rsvp import _process_rsvp_submission
from core.views.decoratori import noindex

MESAJ_PREVIZUALIZARE = "Previzualizare: răspunsurile se pot trimite după publicarea invitației."


@noindex
@xframe_options_sameorigin
def invitatie_publica_by_slug(request, slug_or_id: str):
    inv = gaseste_invitatia(slug_or_id)
    if not inv or not vizibila(request, inv):  # nepublicată = inexistentă pentru public
        return render(request, "404.html", status=404)
    if e_expirata(inv):
        return render(request, "utilizator/inv_expirata.html", {"inv": inv}, status=410)

    deblocata, eroare = verifica_parola(request, inv)
    if not deblocata:
        context = {"inv": inv, "error": eroare} if eroare else {"inv": inv}
        return render(request, "utilizator/inv_password.html", context)

    if request.method == "GET":
        inregistreaza_vizualizare(request, inv)

    previzualizare = e_previzualizare(request, inv)
    if request.method == "POST" and previzualizare and not request.POST.get("_pw_check"):
        messages.info(request, MESAJ_PREVIZUALIZARE)  # fără răspunsuri false de la echipă
        return redirect("inv_publica", slug_or_id=slug_or_id)

    inchis = rsvp_inchis(inv)
    if request.method == "POST" and inchis and not request.POST.get("_pw_check"):
        messages.error(request, "Ne pare rău, perioada de confirmare s-a încheiat.")
        return redirect("inv_publica", slug_or_id=slug_or_id)

    raspuns = _process_rsvp_submission(request, inv, "inv_publica", {"slug_or_id": slug_or_id})
    if raspuns:
        return raspuns

    sablon, context = pagina_publica(request, inv, inchis)
    context["previzualizare_nepublicata"] = previzualizare
    return render(request, sablon, context)
