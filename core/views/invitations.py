"""
Invitation CRUD views: catalog, create, delete, edit, list, public access.
"""
from datetime import date
from types import SimpleNamespace

from datetime import datetime as _dt

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.decorators.clickjacking import xframe_options_sameorigin
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DeleteView, UpdateView

from core.services.parametri import uuid_valid
from core.features import CATEGORII_ALTE_EVENIMENTE, activ, categorie_sablon_vizibila
from core.forms import InvitatieForm
from core.models import Invitatie, Templates

from ._base import (
    _build_gallery_access_url,
    _gallery_session_key,
    _get_accessible_events,
    _process_rsvp_submission,
    _user_can_create_event,
    user_has_perm,
)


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


class InvitatieCreateView(LoginRequiredMixin, CreateView):
    model = Invitatie
    template_name = "creare_invitatie.html"
    form_class = InvitatieForm

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            can, msg = _user_can_create_event(request.user)
            if not can:
                messages.warning(request, msg)
                return redirect("preturi")
        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["owner"] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        return f"{reverse('edit')}?inv={self.object.id}"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["sidebar_active"] = "edit"
        context["is_create_view"] = True
        return context


class InvitatieDeleteView(LoginRequiredMixin, DeleteView):
    model = Invitatie
    template_name = "sterge_invitatie.html"
    success_url = reverse_lazy("dashboard")

    def get_queryset(self):
        return Invitatie.objects.filter(owner=self.request.user)

    def get_object(self, queryset=None):
        queryset = queryset or self.get_queryset()
        invitation_id = self.kwargs.get("pk") or self.request.GET.get("inv")
        if not invitation_id:
            raise Http404("Invitatia nu a fost gasita.")
        return get_object_or_404(queryset, pk=invitation_id)

    def form_valid(self, form):
        obj = self.get_object()
        obj.soft_delete()
        from django.contrib import messages as _msg
        _msg.success(self.request, "Invitația a fost ștearsă.")
        return redirect(self.success_url)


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
        gand_nasi="Suntem onorați să fim alături de voi în această zi specială și să pășim împreună în această aventură.",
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


def _hash_invitation_password(form, obj):
    """Hash access_password if a new value was submitted; keep existing if blank.

    If clear_password is checked, the password is explicitly removed.
    """
    from django.contrib.auth.hashers import make_password
    if form.cleaned_data.get("clear_password"):
        obj.access_password = ""
        return
    raw = (form.cleaned_data.get("access_password") or "").strip()
    clear = form.cleaned_data.get("clear_password", False)

    if raw:
        obj.access_password = make_password(raw)
    elif clear:
        # Explicit request to remove the password
        obj.access_password = ""
    elif obj.pk:
        # Keep the existing hash — don't overwrite with empty
        obj.access_password = Invitatie.objects.filter(pk=obj.pk).values_list(
            "access_password", flat=True
        ).first() or ""
    else:
        obj.access_password = ""


class CreateViewInfo(LoginRequiredMixin, UpdateView):
    model = Invitatie
    form_class = InvitatieForm
    template_name = "utilizator/info_nunta.html"
    success_url = reverse_lazy("dashboard")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["owner"] = self.request.user
        return kwargs

    def get_object(self, queryset=None):
        accessible = _get_accessible_events(self.request.user)
        invitation_id = self.request.GET.get("inv") or self.kwargs.get("pk")
        if invitation_id:
            if not uuid_valid(invitation_id):
                raise Http404("No invitation available for editing.")
            obj = get_object_or_404(accessible, pk=invitation_id)
        else:
            obj = accessible.order_by("-created_at").first()
            if not obj:
                raise Http404("No invitation available for editing.")
        if not user_has_perm(self.request.user, obj, "edit_event"):
            raise Http404("No invitation available for editing.")
        return obj

    def get(self, request, *args, **kwargs):
        try:
            return super().get(request, *args, **kwargs)
        except Http404:
            messages.info(request, "Creeaza mai intai o invitatie.")
            return redirect("creare_invitatie")

    def post(self, request, *args, **kwargs):
        try:
            return super().post(request, *args, **kwargs)
        except Http404:
            messages.info(request, "Creeaza mai intai o invitatie.")
            return redirect("creare_invitatie")

    def form_valid(self, form):
        obj = form.save(commit=False)
        _hash_invitation_password(form, obj)
        # ── Slug lock: if invitation was already live, preserve existing slug ──
        if obj.pk:
            original = Invitatie.objects.filter(pk=obj.pk).values(
                "link_personalizat", "rsvp_activ"
            ).first()
            if original and original["rsvp_activ"] and original["link_personalizat"]:
                obj.link_personalizat = original["link_personalizat"]
        obj.save()
        form.save_m2m()
        messages.success(self.request, "Invitația a fost salvată.")
        return redirect(self.get_success_url())

    def get_success_url(self):
        return f"{reverse('edit')}?inv={self.object.id}"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        obj = self.object
        context["sidebar_active"] = "edit"
        context["current_invitation"] = obj
        context["sidebar_active_invitation_id"] = str(obj.id)
        context["is_create_view"] = False
        context["inv_id"] = str(obj.id)

        slug = obj.link_personalizat or str(obj.id)
        context["inv_public_url"] = f"/inv/{slug}/"

        if obj.sablon:
            tpl = Templates.objects.filter(template_url=obj.sablon).first()
            context["invitation_template"] = tpl

        return context


@login_required
def invitatiile_mele(request):
    """List logged-in user's invitations with filters and basic KPIs."""
    from django.core.paginator import Paginator
    from django.db.models import Case, IntegerField, Q, Sum, When
    from django.conf import settings as _settings

    PAGE_SIZE = getattr(_settings, "INVITATII_PAGE_SIZE", 12)

    qs = (
        _get_accessible_events(request.user)
        .select_related("owner")
        .annotate(
            confirmed_people=Sum(
                Case(
                    When(
                        raspunsuri__confirmare=True,
                        then="raspunsuri__numar_persoane",
                    ),
                    default=0,
                    output_field=IntegerField(),
                )
            )
        )
    )

    q = (request.GET.get("q") or "").strip()
    if q:
        qs = qs.filter(
            Q(prenume_mireasa__icontains=q)
            | Q(prenume_mire__icontains=q)
            | Q(nume_mireasa__icontains=q)
            | Q(nume_mire__icontains=q)
            | Q(link_personalizat__icontains=q)
            | Q(oras__icontains=q)
        )

    status = (request.GET.get("status") or "").strip()
    if status == "live":
        qs = qs.filter(rsvp_activ=True)
    elif status == "draft":
        qs = qs.filter(rsvp_activ=False)

    sort = (request.GET.get("sort") or "").strip() or "-created_at"
    if sort not in {"-created_at", "data_nunti", "-confirmed_people"}:
        sort = "-created_at"
    qs = qs.order_by(sort)

    paginator = Paginator(qs, PAGE_SIZE)
    try:
        page_number = int(request.GET.get("page", 1))
    except (ValueError, TypeError):
        page_number = 1
    page_obj = paginator.get_page(page_number)

    return render(
        request,
        "utilizator/invitatiile_mele.html",
        {
            "page_obj": page_obj,
            "is_paginated": paginator.num_pages > 1,
            "sidebar_active": "invitatiile_mele",
        },
    )


@login_required
def invitatie_hub(request, pk):
    """Per-invitation management hub — all tools scoped to one event."""
    from django.db.models import Case, IntegerField, Sum, When

    accessible = _get_accessible_events(request.user)
    inv = get_object_or_404(accessible, pk=pk)

    confirmed = inv.raspunsuri.filter(confirmare=True).aggregate(
        total=Sum(
            Case(
                When(confirmare=True, then="numar_persoane"),
                default=0,
                output_field=IntegerField(),
            )
        )
    )["total"] or 0

    refused = inv.raspunsuri.filter(confirmare=False).count()
    pending = inv.raspunsuri.filter(confirmare__isnull=True).count()

    slug = inv.link_personalizat or str(inv.id)
    public_url = f"/inv/{slug}/"

    return render(request, "utilizator/invitatie_hub.html", {
        "inv": inv,
        "confirmed": confirmed,
        "refused": refused,
        "pending": pending,
        "public_url": public_url,
        "inv_id": str(inv.id),
        "sidebar_active": "invitatiile_mele",
    })


@xframe_options_sameorigin
def invitatie_publica_by_slug(request, slug_or_id: str):
    import hashlib
    from datetime import date as _date
    from uuid import UUID as _UUID
    from core.models import InvitatieView

    inv = Invitatie.objects.filter(link_personalizat=slug_or_id).first()
    if not inv:
        try:
            _ = _UUID(slug_or_id)
            inv = get_object_or_404(Invitatie, id=slug_or_id)
        except ValueError:
            inv = None

    if not inv:
        return render(request, "404.html", status=404)

    # ── Expiry check ──────────────────────────────────────────────────────
    if inv.expiry_date and inv.expiry_date < _date.today():
        return render(request, "utilizator/inv_expirata.html", {"inv": inv}, status=410)

    # ── Password protection ───────────────────────────────────────────────
    from django.contrib.auth.hashers import check_password as _check_pw, is_password_usable, make_password as _make_pw
    _pw_session_key = f"inv_access_{inv.id}"
    if inv.access_password:
        unlocked = request.session.get(_pw_session_key, False)
        if not unlocked:
            if request.method == "POST" and request.POST.get("_pw_check"):
                entered = request.POST.get("access_password", "").strip()
                stored = inv.access_password

                if is_password_usable(stored):
                    # Normal path: properly hashed password
                    valid = _check_pw(entered, stored)
                else:
                    # Legacy plain-text password: compare and immediately re-hash
                    valid = (entered == stored)
                    if valid:
                        inv.access_password = _make_pw(entered)
                        inv.save(update_fields=["access_password"])

                if valid:
                    request.session[_pw_session_key] = True
                else:
                    return render(request, "utilizator/inv_password.html", {
                        "inv": inv, "error": "Parolă incorectă."
                    })
            else:
                return render(request, "utilizator/inv_password.html", {"inv": inv})

    # ── Track anonymous view (GET only, skip bots/editors) ───────────────
    if request.method == "GET":
        ua = request.META.get("HTTP_USER_AGENT", "")
        is_bot = any(b in ua.lower() for b in ("bot", "crawl", "spider", "python", "curl"))
        is_owner = request.user.is_authenticated and getattr(inv, "owner_id", None) == request.user.id
        if not is_bot and not is_owner:
            ip = (
                request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[0].strip()
                or request.META.get("REMOTE_ADDR", "")
            )
            ip_hash = hashlib.sha256(ip.encode()).hexdigest()
            device = "mobile" if "mobile" in ua.lower() else (
                "tablet" if "tablet" in ua.lower() else "desktop"
            )
            is_first_view = not InvitatieView.objects.filter(invitatie=inv).exists()
            InvitatieView.objects.create(
                invitatie=inv, ip_hash=ip_hash, device=device
            )
            if is_first_view:
                from core.notificari import notifica_prima_vizualizare
                try:
                    notifica_prima_vizualizare(inv)
                except Exception:
                    pass

    # ── RSVP status ───────────────────────────────────────────────────────
    rsvp_closed = False
    if inv.rsvp_deadline and inv.rsvp_deadline < _date.today():
        rsvp_closed = True
    if not inv.rsvp_activ:
        rsvp_closed = True

    if request.method == "POST" and rsvp_closed and not request.POST.get("_pw_check"):
        from django.contrib import messages as _messages
        _messages.error(request, "Ne pare rău, perioada de confirmare s-a încheiat.")
        return redirect("inv_publica", slug_or_id=slug_or_id)

    redirect_response = _process_rsvp_submission(
        request,
        inv,
        "inv_publica",
        {"slug_or_id": slug_or_id},
    )
    if redirect_response:
        return redirect_response

    template_url = f"modele/{inv.sablon or 'nunta_minimalist.html'}"
    slug_public = inv.link_personalizat or str(inv.id)
    session_token = request.session.get(_gallery_session_key(inv.id), "")
    gallery_access_url = (
        _build_gallery_access_url(request, inv, slug_public, session_token)
        if session_token
        else ""
    )
    from django.conf import settings as _settings
    site_url = getattr(_settings, "SITE_URL", "http://localhost:8000").rstrip("/")
    return render(
        request,
        template_url,
        {
            "obj": inv,
            "detalii": inv,
            "gallery_access_url": gallery_access_url,
            "is_preview": False,
            "rsvp_closed": rsvp_closed,
            "is_public": inv.is_public,
            "site_url": site_url,
        },
    )


# ── Text-only fields safe to autosave (no images, no owner FK) ───────────────
_AUTOSAVE_TEXT = [
    "intro_miri", "gand_miri", "oras",
    "nume_mireasa", "prenume_mireasa", "nume_mire", "prenume_mire",
    "gand_nasi", "nume_nas", "nume_nasa",
    "gand_parinti_mireasa", "nume_mama_mireasa", "nume_tata_mireasa",
    "gand_parinti_mire", "nume_mama_mire", "nume_tata_mire",
    "civila_nume_locatie", "civila_ora", "civila_link_maps",
    "biserica_nume", "ora_biserica", "religioasa_link_maps",
    "locatie_eveniment", "ora_locatie", "petrecere_link_maps",
    "gallery_guest_message",
]
_AUTOSAVE_DATE = {"data_nunti", "rsvp_deadline", "expiry_date"}
_AUTOSAVE_INT  = {"total_guests_expected"}
_AUTOSAVE_BOOL = {"rsvp_activ", "is_public"}
_AUTOSAVE_LINK = {"link_personalizat"}
_ALL_AUTOSAVE  = set(_AUTOSAVE_TEXT) | _AUTOSAVE_DATE | _AUTOSAVE_INT | _AUTOSAVE_BOOL | _AUTOSAVE_LINK


@login_required
@require_POST
def invitatie_autosave(request):
    invitation_id = request.POST.get("inv")
    if not invitation_id:
        return JsonResponse({"ok": False, "error": "Missing inv"}, status=400)

    accessible = _get_accessible_events(request.user)
    try:
        obj = accessible.get(pk=invitation_id)
    except Exception:
        return JsonResponse({"ok": False, "error": "Not found"}, status=404)

    if not user_has_perm(request.user, obj, "edit_event"):
        return JsonResponse({"ok": False, "error": "Permission denied"}, status=403)

    updated = []
    for field in _ALL_AUTOSAVE:
        if field not in request.POST:
            continue
        # Slug is locked once the invitation is live
        if field == "link_personalizat" and obj.rsvp_activ and obj.link_personalizat:
            continue
        raw = request.POST[field]
        try:
            if field in _AUTOSAVE_DATE:
                val = _dt.strptime(raw, "%Y-%m-%d").date() if raw else None
            elif field in _AUTOSAVE_INT:
                val = int(raw) if raw else 0
            elif field in _AUTOSAVE_BOOL:
                val = raw in ("true", "1", "on")
            else:
                val = raw
        except (ValueError, TypeError):
            continue
        setattr(obj, field, val)
        updated.append(field)

    if not updated:
        return JsonResponse({"ok": True, "saved_at": None, "fields": []})

    try:
        obj.save(update_fields=updated)
    except Exception as exc:
        return JsonResponse({"ok": False, "error": str(exc)}, status=500)

    return JsonResponse({"ok": True, "saved_at": timezone.now().isoformat(), "fields": updated})
