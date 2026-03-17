from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, UpdateView, DeleteView, ListView
from django.http import Http404

from .models import Invitatie, DesignTheme
from .forms import InvitatieForm
from .services import DashboardService
from apps.guests.models import Raspunsuri

# --- DASHBOARD ---
@login_required
def dashboard_viewer(request):
    kpis = DashboardService.get_user_stats(request.user)
    recent_activity = Raspunsuri.objects.filter(invitatie__owner=request.user).order_by("-created_at")[:5]
    latest_invites = Invitatie.objects.filter(owner=request.user).order_by("-created_at")[:3]

    context = {
        "sidebar_active": "dashboard",
        "kpis": kpis,
        "recent_activity": recent_activity,
        "latest_invites": latest_invites,
    }
    return render(request, "utilizator/dashboard.html", context)

# --- CRUD INVITATII ---
class InvitatieCreateView(LoginRequiredMixin, CreateView):
    model = Invitatie
    form_class = InvitatieForm
    template_name = "creare_invitatie.html"

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["owner"] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)

    def get_success_url(self):
        # Redirectionam catre Edit dupa creare
        return reverse('events:edit') + f"?inv={self.object.id}"

class InvitatieUpdateView(LoginRequiredMixin, UpdateView):
    model = Invitatie
    form_class = InvitatieForm
    template_name = "utilizator/info_nunta.html"

    def get_object(self, queryset=None):
        # Luam invitatia din URL (?inv=UUID) sau ultima creata
        inv_id = self.request.GET.get("inv") or self.kwargs.get("pk")
        qs = Invitatie.objects.filter(owner=self.request.user)
        
        if inv_id:
            return get_object_or_404(qs, pk=inv_id)
        
        obj = qs.order_by("-created_at").first()
        if not obj:
            raise Http404("Nu ai nicio invitatie.")
        return obj

    def get_success_url(self):
        return reverse('events:edit') + f"?inv={self.object.id}"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["sidebar_active"] = "edit"
        ctx["current_invitation"] = self.object
        return ctx

class InvitatieDeleteView(LoginRequiredMixin, DeleteView):
    model = Invitatie
    template_name = "sterge_invitatie.html"
    success_url = reverse_lazy("events:dashboard")

    def get_queryset(self):
        return Invitatie.objects.filter(owner=self.request.user)

# --- TEMPLATES / CATALOG ---
def catalog_viewer(request):
    # Logica simplificata pentru catalog
    templates = DesignTheme.objects.all()
    return render(request, "catalog.html", {"valori_dic": templates})

@login_required
def sablon_viewer(request, sablon):
    # Aplica sablonul la invitatia curenta
    tpl = get_object_or_404(DesignTheme, alias=sablon)
    inv_id = request.GET.get("inv")
    
    qs = Invitatie.objects.filter(owner=request.user)
    if inv_id:
        inv = get_object_or_404(qs, id=inv_id)
    else:
        inv = qs.order_by("-created_at").first()
    
    if inv:
        inv.sablon = tpl.template_url
        inv.save()
        messages.success(request, f"Sablonul {tpl.titlu} a fost aplicat!")
        return redirect(reverse('events:edit') + f"?inv={inv.id}")
    
    return redirect('events:create')