"""Editorul invitației: creare, ștergere, editare, salvare automată."""
import logging
from datetime import datetime as _dt

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DeleteView, UpdateView

from core.forms import InvitatieForm
from core.models import Invitatie, Templates
from core.services.acces import _get_accessible_events, user_has_perm
from core.services.pachete import _user_can_create_event
from core.services.parametri import uuid_valid

logger = logging.getLogger(__name__)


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
    except (Invitatie.DoesNotExist, ValidationError, ValueError):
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
    except (IntegrityError, ValidationError, ValueError):  # ex. link personalizat deja folosit (B28)
        logger.exception("Autosave invitație %s eșuat", obj.pk)
        return JsonResponse({"ok": False, "error": "Valorile nu au putut fi salvate."}, status=400)

    return JsonResponse({"ok": True, "saved_at": timezone.now().isoformat(), "fields": updated})
