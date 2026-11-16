"""Confirmarea RSVP a invitatului (pagina publică)."""
from urllib.parse import urlencode
from uuid import UUID as _UUID

from django.contrib import messages
from django.http import Http404
from django.shortcuts import redirect, render

from core.models import Invitatie, Raspunsuri
from core.services.invitatie_publica import e_expirata, rsvp_inchis, verifica_parola
from core.services.publicare import e_previzualizare, vizibila
from core.services.rsvp import _process_rsvp_submission
from core.views.decoratori import noindex


def _get_inv_by_slug_or_id(slug_or_id: str):
    inv = Invitatie.objects.filter(link_personalizat=slug_or_id).first()
    if not inv:
        try:
            _ = _UUID(slug_or_id)
            inv = Invitatie.objects.filter(id=slug_or_id).first()
        except ValueError:
            pass
    return inv


@noindex
def rsvp_confirmare(request, slug_or_id: str):
    """
    POST: Process RSVP submission, then redirect to GET confirmation page.
    GET:  Show the confirmation/thank-you page (rsvp_confirmare.html).
    """
    inv = _get_inv_by_slug_or_id(slug_or_id)
    if not inv or not vizibila(request, inv):  # nepublicată = inexistentă pentru public
        raise Http404("Invitatia nu a fost gasita.")

    if request.method == "POST":
        if e_previzualizare(request, inv):  # echipa nu creează răspunsuri înainte de publicare
            return redirect("inv_publica", slug_or_id=slug_or_id)
        # B48: aceleași reguli ca pagina invitației — expirată, cu parolă nedeblocată
        # sau RSVP închis → nu se salvează nimic.
        deblocata, _ = verifica_parola(request, inv)
        if e_expirata(inv) or not deblocata:
            return redirect("inv_publica", slug_or_id=slug_or_id)
        if rsvp_inchis(inv):
            messages.error(request, "Ne pare rău, perioada de confirmare s-a încheiat.")
            return redirect("inv_publica", slug_or_id=slug_or_id)

        # _process_rsvp_submission handles validation, saving, notifications.
        # On success it returns a redirect we ignore; on error it returns None.
        result = _process_rsvp_submission(
            request,
            inv,
            "rsvp_confirmare",
            {"slug_or_id": slug_or_id},
        )
        if result is None:
            # Validation errors — go back to invitation
            return redirect("inv_publica", slug_or_id=slug_or_id)

        # Build GET confirmation URL with result context
        raspuns = (request.POST.get("raspuns") or "").strip().lower()
        nr = (request.POST.get("numar_persoane") or "1").strip()
        meniu = (request.POST.get("meniu") or "").strip()
        qs = urlencode({"raspuns": raspuns, "nr": nr, "meniu": meniu})
        from django.urls import reverse
        base = reverse("rsvp_confirmare", kwargs={"slug_or_id": slug_or_id})
        return redirect(f"{base}?{qs}")

    # GET — show confirmation/thank-you page
    raspuns = (request.GET.get("raspuns") or "").strip().lower()
    nr_raw = (request.GET.get("nr") or "1").strip()
    meniu = (request.GET.get("meniu") or "").strip()

    try:
        numar_persoane = max(1, int(nr_raw))
    except (ValueError, TypeError):
        numar_persoane = 1

    meniu_labels = dict(Raspunsuri.MENIU_CHOICES)
    meniu_display = meniu_labels.get(meniu, "")

    inv_slug = inv.link_personalizat or str(inv.id)
    from django.urls import reverse
    inv_url = reverse("inv_publica", kwargs={"slug_or_id": inv_slug})

    event_name = str(inv)

    context = {
        "raspuns": raspuns,
        "inv": event_name,
        "numar_persoane": numar_persoane,
        "meniu": meniu,
        "meniu_display": meniu_display,
        "inv_url": inv_url,
    }
    return render(request, "rsvp_confirmare.html", context)
