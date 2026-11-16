"""Lista de răspunsuri a organizatorului (filtre, paginare, export). Logica: services/raspunsuri.py."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from core.models import Invitatie
from core.services.acces import _get_selected_event, user_can_access_event
from core.services.pachete import EXPORTURI
from core.services.parametri import uuid_valid
from core.services.raspunsuri import adauga_manual, context_lista, raspunsuri_filtrate, scrie_csv
from core.views.pachet_necesar import lipseste


def _adauga(request):
    invitatie_id = uuid_valid(request.POST.get("invitatie_id"))  # B62: id invalid → 404, nu 500
    if not invitatie_id:
        raise Http404("Invitatia nu a fost gasita.")
    inv = get_object_or_404(Invitatie, id=invitatie_id)
    if not user_can_access_event(request.user, inv):
        raise Http404("Invitatia nu a fost gasita.")
    eroare = adauga_manual(inv, request.POST)
    if eroare:
        messages.error(request, eroare)
    return redirect("raspunsurile_mele")


def _export_csv(qs):
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="raspunsuri.csv"'
    scrie_csv(qs, response)
    return response


@login_required
def raspunsurile_mele(request):
    """Răspunsurile RSVP: listă cu filtre și statistici, adăugare manuală (POST), export CSV (?export=csv)."""
    if request.method == "POST":
        return _adauga(request)
    # _get_selected_event citește ?inv= > sesiune > prima invitație
    curenta, invitatii, _ = _get_selected_event(request)
    invitatii = invitatii.order_by("-created_at")
    qs = raspunsuri_filtrate(curenta, invitatii.values_list("id", flat=True), request.GET)
    if (request.GET.get("export") or "").lower() == "csv":
        blocat = lipseste(request, curenta, EXPORTURI) if curenta else None  # B12
        return blocat or _export_csv(qs)
    context = context_lista(curenta, invitatii, qs, request.GET.get("page"))
    return render(request, "raspunsurile_mele.html", context)
