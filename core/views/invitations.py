"""
Invitation CRUD views: catalog, create, delete, edit, list, public access.
"""
from datetime import date
from types import SimpleNamespace
from uuid import UUID

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, DeleteView, UpdateView

from core.forms import InvitatieForm
from core.models import Invitatie, Templates

from ._base import (
    _build_gallery_access_url,
    _gallery_session_key,
    _get_accessible_events,
    _process_rsvp_submission,
    _resolve_invitation,
    _user_can_create_event,
    user_has_perm,
)


def catalog_viewer(request):
    qs = Templates.objects.all()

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
    qs = qs.order_by(sort_map.get(sort_selectat, "-id"))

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


def _build_preview_invitation(template_obj):
    return SimpleNamespace(
        prenume_mireasa="Ana",
        nume_mireasa="Popescu",
        prenume_mire="Mihai",
        nume_mire="Ionescu",
        intro_miri="Cu drag, alături de familiile noastre",
        gand_miri="Abia așteptăm să sărbătorim împreună cu voi.",
        data_nunti=date(2026, 3, 21),
        oras="Cluj-Napoca",
        imagine_coperta=None,
        mireasa_poza=None,
        mire_poza=None,
        nume_nasa="Ioana Pop",
        nume_nas="Andrei Pop",
        gand_nasi="Suntem onorați să fim alături de voi.",
        nasa_poza=None,
        nas_poza=None,
        nume_mama_mireasa="Maria Popescu",
        nume_tata_mireasa="Ion Popescu",
        gand_parinti_mireasa="Cu drag și emoție vă așteptăm.",
        parinti_mireasa_mama_poza=None,
        parinti_mireasa_tata_poza=None,
        nume_mama_mire="Elena Ionescu",
        nume_tata_mire="Gheorghe Ionescu",
        gand_parinti_mire="Suntem recunoscători pentru sprijinul vostru.",
        parinti_mire_mama_poza=None,
        parinti_mire_tata_poza=None,
        civila_nume_locatie="Primăria Centrală",
        civila_ora="12:00",
        civila_link_maps="https://maps.google.com",
        civila_poza_locatie=None,
        biserica_nume="Biserica Sf. Mihail",
        ora_biserica="14:30",
        religioasa_link_maps="https://maps.google.com",
        religioasa_poza_locatie=None,
        locatie_eveniment="Hotel Grand Italia",
        ora_locatie="17:00",
        petrecere_link_maps="https://maps.google.com",
        petrecere_poza_locatie=None,
        rsvp_deadline=date(2026, 2, 28),
        sablon=template_obj.template_url,
    )


def afisare_model(request, model):
    preview = get_object_or_404(Templates, alias=model)

    preview_obj = _build_preview_invitation(preview)

    return render(
        request,
        f"modele/{preview.template_url}",
        {
            "obj": preview_obj,
            "detalii": preview_obj,
            "is_preview": True,
            "template_alias": preview.alias,
        },
    )


@login_required
def sablon_viewer(request, sablon):
    template_info = get_object_or_404(Templates, alias=sablon)
    invitation_id = request.GET.get("inv", "")

    accessible = _get_accessible_events(request.user)
    invitatie = None
    if invitation_id:
        invitatie = accessible.filter(id=invitation_id).first()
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

    def get_success_url(self):
        return f"{reverse('edit')}?inv={self.object.id}"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["sidebar_active"] = "edit"
        context["current_invitation"] = self.object
        context["sidebar_active_invitation_id"] = str(self.object.id)
        context["is_create_view"] = False
        return context


@login_required
def invitatiile_mele(request):
    """List logged-in user's invitations with filters and basic KPIs."""
    from django.db.models import Case, IntegerField, Q, Sum, When

    qs = (
        _get_accessible_events(request.user)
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

    return render(
        request,
        "utilizator/invitatiile_mele.html",
        {"invitatii": qs, "sidebar_active": "invitatiile_mele"},
    )


def invitatie_publica_by_slug(request, slug_or_id: str):
    from datetime import date as _date
    from uuid import UUID as _UUID

    inv = Invitatie.objects.filter(link_personalizat=slug_or_id).first()
    if not inv:
        try:
            _ = _UUID(slug_or_id)
            inv = get_object_or_404(Invitatie, id=slug_or_id)
        except ValueError:
            inv = None

    if not inv:
        return render(request, "404.html", status=404)

    # Verifică dacă RSVP este activ și dacă deadline-ul nu a trecut
    rsvp_closed = False
    rsvp_deadline_passed = False
    if inv.rsvp_deadline and inv.rsvp_deadline < _date.today():
        rsvp_deadline_passed = True
    if not inv.rsvp_activ or rsvp_deadline_passed:
        rsvp_closed = True

    if request.method == "POST" and rsvp_closed:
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

    template_url = f"modele/{inv.sablon}"
    slug_public = inv.link_personalizat or str(inv.id)
    session_token = request.session.get(_gallery_session_key(inv.id), "")
    gallery_access_url = (
        _build_gallery_access_url(request, inv, slug_public, session_token)
        if session_token
        else ""
    )
    return render(
        request,
        template_url,
        {
            "obj": inv,
            "detalii": inv,
            "gallery_access_url": gallery_access_url,
            "is_preview": False,
            "rsvp_closed": rsvp_closed,
        },
    )
