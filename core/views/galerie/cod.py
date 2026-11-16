"""Organizatorul: codul QR al galeriei (regenerare) și oprirea încărcărilor (B92)."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST

from core.models import Invitatie
from core.services import galerie_cod
from core.services.pachete import GALERIE
from core.views.pachet_necesar import lipseste


def _invitatia_organizatorului(request, pk):
    invitatie = get_object_or_404(Invitatie, pk=pk)
    if not (request.user.is_staff or invitatie.owner_id == request.user.id):
        raise Http404
    return invitatie


@login_required
@require_POST
def galerie_cod_regenereaza(request, pk):
    """QR-ul vechi nu mai funcționează; tokenurile deja emise rămân valide."""
    invitatie = _invitatia_organizatorului(request, pk)
    blocat = lipseste(request, invitatie, GALERIE)
    if blocat:
        return blocat
    galerie_cod.regenereaza(invitatie)
    messages.success(request, "Codul QR a fost regenerat. Descarcă și printează QR-ul nou — cel vechi nu mai "
                              "funcționează. Invitații intrați deja își păstrează accesul.")
    return redirect("galerie_statistici", pk=invitatie.pk)


@login_required
@require_POST
def galerie_incarcari_comuta(request, pk):
    """Oprește sau repornește încărcările invitaților; galeria rămâne vizibilă."""
    invitatie = _invitatia_organizatorului(request, pk)
    blocat = lipseste(request, invitatie, GALERIE)
    if blocat:
        return blocat
    invitatie.galerie_incarcari_oprite = request.POST.get("oprite") == "1"
    invitatie.save(update_fields=["galerie_incarcari_oprite"])
    messages.success(request, "Încărcările invitaților sunt oprite. Galeria rămâne vizibilă."
                     if invitatie.galerie_incarcari_oprite else "Invitații pot încărca din nou fișiere.")
    return redirect("galerie_statistici", pk=invitatie.pk)
