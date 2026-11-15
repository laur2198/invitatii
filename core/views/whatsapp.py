"""
Generator mesaje WhatsApp — generează mesaje personalizate per invitat.
Fără stocare numere. Organizatorul trimite, platforma generează.
"""
from datetime import date

from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.urls import reverse

from core.services.parametri import uuid_valid
from core.models import GrupInvitati, Invitatie, Raspunsuri

from core.services.acces import _get_accessible_events

TIPURI = {
    "invitatie": "Invitație",
    "reminder": "Reminder",
    "galerie": "Galerie foto",
}


def _build_mesaj(tip, prenume, eveniment, data_str, locatie, zile, rsvp_url, site_url, galerie_url):
    if tip == "invitatie":
        parts = [f"Bună {prenume}! Te invităm cu drag la {eveniment} 🎉"]
        detalii = []
        if data_str:
            detalii.append(f"📅 {data_str}")
        if locatie:
            detalii.append(f"📍 {locatie}")
        if detalii:
            parts.append(" · ".join(detalii))
        parts.append(f"Confirmă prezența: {rsvp_url}")
        parts.append(f"Detalii complete: {site_url}")
        return "\n".join(parts)

    if tip == "reminder":
        parts = []
        if zile and int(zile) > 0:
            parts.append(f"Bună {prenume}! Mai sunt {zile} zile până la {eveniment} 💍")
        else:
            parts.append(f"Bună {prenume}! Evenimentul {eveniment} se apropie! 💍")
        parts.append("N-am primit încă răspunsul tău 🙏")
        parts.append(f"Confirmă în 2 minute: {rsvp_url}")
        return "\n".join(parts)

    if tip == "galerie":
        return (
            f"Bună {prenume}! Galeria foto e live 📸🎊\n"
            f"Toate amintirile de la {eveniment}, într-un singur loc.\n"
            f"Accesează: {galerie_url}"
        )

    return ""


@login_required
def whatsapp_generator(request):
    invitatii = _get_accessible_events(request.user).order_by("-created_at")

    inv_id = uuid_valid(request.GET.get("inv"))
    tip = (request.GET.get("tip") or "invitatie").strip()
    if tip not in TIPURI:
        tip = "invitatie"
    grup_id = (request.GET.get("grup") or "").strip()
    status_f = (request.GET.get("status") or "").strip()

    inv = None
    grupuri = []
    mesaje = []

    # Auto-select if only one invitation
    if inv_id:
        inv = invitatii.filter(id=inv_id).first()
    elif invitatii.count() == 1:
        inv = invitatii.first()

    if inv:
        grupuri = list(GrupInvitati.objects.filter(invitatie=inv).order_by("nume"))

        qs = Raspunsuri.objects.filter(invitatie=inv).order_by("nume", "prenume")
        if grup_id:
            qs = qs.filter(grupuri__pk=grup_id)
        if status_f == "da":
            qs = qs.filter(raspuns=Raspunsuri.RASPUNS_DA)
        elif status_f == "nu":
            qs = qs.filter(raspuns=Raspunsuri.RASPUNS_NU)
        elif status_f == "poate":
            qs = qs.filter(raspuns=Raspunsuri.RASPUNS_POATE)
        elif status_f == "neconfirmati":
            qs = qs.exclude(raspuns=Raspunsuri.RASPUNS_DA)

        slug = inv.link_personalizat or str(inv.id)
        site_url = request.build_absolute_uri(
            reverse("inv_publica", kwargs={"slug_or_id": slug})
        )
        rsvp_url = request.build_absolute_uri(
            reverse("rsvp_confirmare", kwargs={"slug_or_id": slug})
        )
        galerie_url = request.build_absolute_uri(
            reverse("galerie_publica", kwargs={"slug_or_id": slug})
        )

        eveniment = str(inv)
        data_str = inv.data_nunti.strftime("%d %B %Y") if inv.data_nunti else ""
        locatie = inv.oras or inv.locatie_eveniment or ""

        zile = ""
        if inv.data_nunti:
            delta = (inv.data_nunti - date.today()).days
            zile = str(max(0, delta))

        for guest in qs:
            prenume = guest.prenume or "Dragă prieten"
            mesaj = _build_mesaj(tip, prenume, eveniment, data_str, locatie, zile, rsvp_url, site_url, galerie_url)
            mesaje.append({"guest": guest, "mesaj": mesaj})

    context = {
        "invitatii": invitatii,
        "inv": inv,
        "grupuri": grupuri,
        "mesaje": mesaje,
        "tip": tip,
        "tipuri": TIPURI,
        "grup_id": grup_id,
        "status_f": status_f,
        "sidebar_active": "whatsapp",
    }
    return render(request, "utilizator/whatsapp.html", context)
