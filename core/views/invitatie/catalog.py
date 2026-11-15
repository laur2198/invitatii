"""Catalogul de șabloane: listă, preview, aplicarea unui șablon."""
from datetime import date
from types import SimpleNamespace

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from core.features import CATEGORII_ALTE_EVENIMENTE, activ, categorie_sablon_vizibila
from core.models import Templates
from core.services.acces import _get_accessible_events, user_has_perm
from core.services.parametri import uuid_valid


def _sabloane_vizibile():
    qs = Templates.objects.all()
    if not activ("sabloane_alte_evenimente"):
        qs = qs.exclude(categorie__in=CATEGORII_ALTE_EVENIMENTE)
    return qs


def _sablon_vizibil_sau_404(alias):
    sablon = get_object_or_404(Templates, alias=alias)
    if not categorie_sablon_vizibila(sablon.categorie):
        raise Http404("Șablon indisponibil.")
    return sablon


def catalog_viewer(request):
    qs = _sabloane_vizibile()

    event_selectat = request.GET.get("event", "all")
    stil_selectat = request.GET.get("stil", "all")
    sort_selectat = request.GET.get("sort", "newest")

    if event_selectat and event_selectat != "all":
        qs = qs.filter(categorie=event_selectat)
    if stil_selectat and stil_selectat != "all":
        qs = qs.filter(stil=stil_selectat)

    sort_map = {
        "newest": "-id",
        "price-asc": "pret",
        "price-desc": "-pret",
        "title": "titlu",
    }
    secondary = sort_map.get(sort_selectat, "-id")
    qs = qs.order_by("categorie", secondary)

    return render(request, "catalog.html", {
        "valori_dic": qs,
        "event_selectat": event_selectat,
        "stil_selectat": stil_selectat,
        "sort_selectat": sort_selectat,
    })


class _FakeImg:
    """Obiect care simulează un ImageField Django pentru preview-ul invitațiilor."""
    def __init__(self, url):
        self.url = url

    def __bool__(self):
        return True

    def __str__(self):
        return self.url


def _build_preview_invitation(template_obj):
    return SimpleNamespace(
        # identitate
        id="00000000-0000-0000-0000-000000000001",
        link_personalizat="preview",
        sablon=template_obj.template_url,
        # cuplu / sărbătorit
        prenume_mireasa="Ana",
        nume_mireasa="Popescu",
        prenume_mire="Mihai",
        nume_mire="Ionescu",
        intro_miri="Cu drag, alături de familiile noastre, vă invităm să fiți martori la începutul poveștii noastre.",
        gand_miri="Abia așteptăm să sărbătorim împreună cu voi această zi de neuitat.",
        data_nunti=date(2026, 9, 12),
        oras="Cluj-Napoca",
        varsta=18,
        # fotografii demo pentru preview
        imagine_coperta=_FakeImg("https://picsum.photos/seed/nunta-coperta/1200/800"),
        mireasa_poza=_FakeImg("https://picsum.photos/seed/mireasa-preview/400/500"),
        mire_poza=_FakeImg("https://picsum.photos/seed/mire-preview/400/500"),
        # nași
        nume_nasa="Ioana Pop",
        nume_nas="Andrei Pop",
        gand_nasi=("Suntem onorați să fim alături de voi în această zi specială "
                   "și să pășim împreună în această aventură."),
        nasa_poza=_FakeImg("https://picsum.photos/seed/nasa-preview/400/500"),
        nas_poza=_FakeImg("https://picsum.photos/seed/nas-preview/400/500"),
        # părinți mireasă
        nume_mama_mireasa="Maria Popescu",
        nume_tata_mireasa="Ion Popescu",
        gand_parinti_mireasa="Cu drag și emoție, vă așteptăm alături de noi la cel mai frumos eveniment.",
        parinti_mireasa_mama_poza=_FakeImg("https://picsum.photos/seed/mama-mireasa/400/500"),
        parinti_mireasa_tata_poza=_FakeImg("https://picsum.photos/seed/tata-mireasa/400/500"),
        # părinți mire
        nume_mama_mire="Elena Ionescu",
        nume_tata_mire="Gheorghe Ionescu",
        gand_parinti_mire="Suntem recunoscători pentru sprijinul și iubirea voastră necondiționată.",
        parinti_mire_mama_poza=_FakeImg("https://picsum.photos/seed/mama-mire/400/500"),
        parinti_mire_tata_poza=_FakeImg("https://picsum.photos/seed/tata-mire/400/500"),
        # locații
        civila_nume_locatie="Primăria Centrală Cluj-Napoca",
        civila_ora="12:00",
        civila_link_maps="https://maps.google.com/?q=Primaria+Cluj-Napoca",
        civila_poza_locatie=_FakeImg("https://picsum.photos/seed/primarie-cluj/800/450"),
        biserica_nume="Biserica Sf. Mihail",
        ora_biserica="14:30",
        religioasa_link_maps="https://maps.google.com/?q=Biserica+Sf+Mihail+Cluj",
        religioasa_poza_locatie=_FakeImg("https://picsum.photos/seed/biserica-sf-mihail/800/450"),
        locatie_eveniment="Hotel Grand Italia",
        ora_locatie="17:00",
        petrecere_link_maps="https://maps.google.com/?q=Hotel+Grand+Italia+Cluj",
        petrecere_poza_locatie=_FakeImg("https://picsum.photos/seed/hotel-grand/800/450"),
        # rsvp & setări
        rsvp_activ=True,
        rsvp_deadline=date(2026, 8, 15),
        total_guests_expected=150,
        is_public=True,
        access_password="",
        expiry_date=None,
        gallery_guest_message="Distribuie amintirile tale din această zi specială în galeria noastră foto!",
        gallery_auto_approve=False,
    )


def afisare_model(request, model):
    preview = _sablon_vizibil_sau_404(model)

    preview_obj = _build_preview_invitation(preview)

    from django.conf import settings as _settings
    site_url = getattr(_settings, "SITE_URL", "http://localhost:8000").rstrip("/")
    return render(
        request,
        f"modele/{preview.template_url}",
        {
            "obj": preview_obj,
            "detalii": preview_obj,
            "is_preview": True,
            "rsvp_closed": False,
            "gallery_access_url": "",
            "is_public": True,
            "site_url": site_url,
            "template_alias": preview.alias,
        },
    )


@login_required
def sablon_viewer(request, sablon):
    template_info = _sablon_vizibil_sau_404(sablon)
    invitation_id = request.GET.get("inv", "")

    accessible = _get_accessible_events(request.user)
    invitatie = None
    if invitation_id:
        invitation_id = uuid_valid(invitation_id)
        invitatie = accessible.filter(id=invitation_id).first() if invitation_id else None
        if not invitatie:
            messages.error(request, "Invitatia selectata nu exista sau nu ai acces la ea.")
            return redirect("catalog")
    else:
        invitatie = accessible.order_by("-created_at").first()
        if not invitatie:
            messages.warning(
                request,
                "Creeaza mai intai o invitatie pentru a aplica un sablon.",
            )
            return redirect("creare_invitatie")
        invitation_id = str(invitatie.id)

    if not user_has_perm(request.user, invitatie, "edit_event"):
        messages.error(request, "Nu ai permisiunea sa editezi aceasta invitatie.")
        return redirect("catalog")

    invitatie.sablon = template_info.template_url
    invitatie.save(update_fields=["sablon"])
    messages.success(
        request,
        f"Sablonul '{template_info.titlu or template_info.alias}' a fost aplicat invitatiei.",
    )
    return redirect(f"{reverse('edit')}?inv={invitation_id}")
