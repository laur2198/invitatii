"""Publicarea invitației și retragerea publicării (doar owner-ul, doar POST)."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST

from core.models import Invitatie
from core.services import oferte, publicare


@login_required
@require_POST
def invitatie_publicare(request, pk):
    invitatie = get_object_or_404(Invitatie, pk=pk, owner=request.user)
    motive = publicare.publica(request.user, invitatie)
    if motive:
        for motiv in motive:
            messages.error(request, motiv)
    else:
        messages.success(request, "Invitația e publicată. Linkul poate fi trimis invitaților.")
        oferta = oferte.oferta_galerie(invitatie)  # S7: oferta de galerie la publicare
        if oferta:
            messages.info(request, "Vreți și pozele invitaților într-un singur loc? Galeria foto/video: "
                                   f"{oferta.eticheta} (din pagina Pachete).")
    return redirect("invitatie_hub", pk=invitatie.pk)


@login_required
@require_POST
def invitatie_retragere(request, pk):
    invitatie = get_object_or_404(Invitatie, pk=pk, owner=request.user)
    publicare.retrage(request.user, invitatie)
    messages.success(request, "Invitația nu mai e publică. Răspunsurile și galeria rămân salvate.")
    return redirect("invitatie_hub", pk=invitatie.pk)
