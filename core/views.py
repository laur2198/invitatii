from django.shortcuts import render
from core.models import Invitatie, Templates, Raspunsuri
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from core.forms import InvitatieForm, SignupForm
from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.shortcuts import render, get_object_or_404
from .models import Invitatie
from types import SimpleNamespace
from datetime import date

def _process_rsvp_submission(request, invitatie, redirect_name, redirect_kwargs=None):
    if request.method != "POST":
        return None

    confirm_raw = (request.POST.get("confirmare") or "").strip().lower()
    confirm_map = {"da": True, "nu": False, "true": True, "false": False, "1": True, "0": False, "on": True, "off": False}
    confirmare = confirm_map.get(confirm_raw)

    nume = (request.POST.get("nume") or "").strip()
    prenume = (request.POST.get("prenume") or "").strip()
    nr_raw = (request.POST.get("numar_persoane") or "").strip()
    mesaj = (request.POST.get("mesaj") or "").strip()

    errors = []
    if confirmare is None:
        errors.append("Alege dacă poți veni (Da/Nu).")
    if not nume:
        errors.append("Completează numele.")
    if not prenume:
        errors.append("Completează prenumele.")

    numar_persoane = None
    try:
        numar_persoane = int(nr_raw)
        if numar_persoane < 1:
            errors.append("Numărul de persoane trebuie să fie cel puțin 1.")
    except (TypeError, ValueError):
        errors.append("Numărul de persoane trebuie să fie un număr întreg.")

    if errors:
        for error in errors:
            messages.error(request, error)
        return None

    Raspunsuri.objects.create(
        invitatie=invitatie,
        confirmare=confirmare,
        nume=nume,
        prenume=prenume,
        numar_persoane=numar_persoane,
        mesaj=mesaj,
    )
    messages.success(request, "Mulțumim! Ți-am înregistrat răspunsul.")
    redirect_kwargs = redirect_kwargs or {}
    return redirect(redirect_name, **redirect_kwargs)

# views.py
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Case, When, IntegerField, Q
from django.shortcuts import render
from core.models import Invitatie

def home_viewer(request):
    return render(request, "index.html")

def catalog_viewer(request):
    return render(request, "catalog.html")

# Create your views here.
def invitatie_viewer (request, model, id):
    invitatie_detalii = Invitatie.objects.get(id = int(id))

    if model == "belvedere_nocturn":
        template = 'modele/belvedere_nocturn.html'
    elif model == "lalea":
        template = 'modele/lalea.html'
    
    return render(request, template, {"detalii": invitatie_detalii})     


def altceva_viewer(request):
    return render(request, "fisier.html")

class InvitatieCreateView(CreateView):
    model = Invitatie
    template_name = "creare_invitatie.html"
    form_class = InvitatieForm
    success_url = reverse_lazy("creare_invitatie")

class InvitatieListView(ListView):
    model = Templates
    template_name = "vizionare_invitatie.html"
    context_object_name = "invitatii"

class InvitatieUpdateView(UpdateView):
    model = Invitatie
    template_name = "editeaza_invitatie.html"
    fields = ["titlu", "continut"]
    success_url = reverse_lazy("vizionare_invitatie")

class InvitatieDeleteView(DeleteView):
    model = Invitatie
    template_name = "sterge_invitatie.html"
    success_url = reverse_lazy("vizionare_invitatie")


def afisare_card(request):
    template_dic = Templates.objects.all()
    template_name = "utilizator/catalog_dashboard.html" if request.user.is_authenticated else "catalog.html"
    return render(request, template_name, {"valori_dic": template_dic})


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
    preview = Templates.objects.get(alias=model)
    return render(
        request,
        "modele/" + preview.template_url,
        {
            "obj": _build_preview_invitation(preview),
            "is_preview": True,
            "template_alias": preview.alias,
        },
    )
    
def sablon_viewer(request, sablon):
    template_info = get_object_or_404(Templates, alias = sablon)
    # context = {""}
    try:
        invitatie = Invitatie.objects.get(owner = request.user)
        invitatie.sablon = template_info.template_url
        invitatie.save()
    except Invitatie.DoesNotExist:
        # context['error'] = "Completeaza datele nunti inate de a alege un sablon"
        print('Completeaza datele nunti inate de a alege un sablon')
    return redirect("dashboard")


def register_viewer(request):
    if request.method == "POST":
        form = SignupForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)  
            return redirect("dashboard") 
    else:
        form = SignupForm()
    return render(request, "register.html", {"form": form})
    
def login_viewer(request):
    if request.method == "POST":
        form = AuthenticationForm(data = request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)  
            return redirect("dashboard") 
    else:
        form = AuthenticationForm()
    return render(request, "login.html", {"form": form})

@login_required
def logout_viewer(request):
    logout(request)
    return redirect('home')
    
def dashboard_viewer(request):
    return render(request, "utilizator/dashboard.html")


class CreateViewInfo(LoginRequiredMixin, CreateView):
    model = Invitatie
    form_class = InvitatieForm
    template_name = "utilizator/info_nunta.html"
    success_url = reverse_lazy("dashboard")

    # trimitem owner către form pentru validarea de unicitate a linkului
    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["owner"] = self.request.user
        return kwargs

    # setăm owner-ul pe instanță înainte de save
    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)
    
# views.py
from django.shortcuts import render, redirect
from django.contrib import messages
from django.utils.dateparse import parse_date
from core.models import Invitatie, Raspunsuri

def afisare_invitatie(request, user_id, nume_mireasa, nume_mire, data_nunti):
    # 1) Convertim data din URL (așteptăm format ISO: YYYY-MM-DD)
    data_obj = parse_date(data_nunti)
    if not data_obj:
        messages.error(request, "Data din link este invalidă (folosește YYYY-MM-DD).")
        return redirect("home")

    # 2) Căutăm invitația (un singur obiect)
    info_invitatie = Invitatie.objects.filter(
        owner_id=int(user_id),
        nume_mireasa=nume_mireasa,
        nume_mire=nume_mire,
        data_nunti=data_obj
    ).first()

    if not info_invitatie:
        messages.error(request, "Invitația nu a fost găsită.")
        return redirect("home")

    # 3) POST = salvăm RSVP
    if request.method == "POST":
        # Confirmare: acceptă da/nu (lowercase din <select>)
        confirm_raw = (request.POST.get("confirmare") or "").strip().lower()
        confirm_map = {"da": True, "nu": False, "true": True, "false": False, "1": True, "0": False, "on": True, "off": False}
        confirmare = confirm_map.get(confirm_raw)

        nume = (request.POST.get("nume") or "").strip()
        prenume = (request.POST.get("prenume") or "").strip()
        nr_raw = (request.POST.get("numar_persoane") or "").strip()
        mesaj = (request.POST.get("mesaj") or "").strip()

        errors = []
        if confirmare is None:
            errors.append("Alege dacă poți veni (Da/Nu).")
        if not nume:
            errors.append("Completează numele.")
        if not prenume:
            errors.append("Completează prenumele.")

        try:
            numar_persoane = int(nr_raw)
            if numar_persoane < 1:
                errors.append("Numărul de persoane trebuie să fie cel puțin 1.")
        except ValueError:
            errors.append("Numărul de persoane trebuie să fie un număr întreg.")
            numar_persoane = None

        if errors:
            for e in errors:
                messages.error(request, e)
        else:
            Raspunsuri.objects.create(
                invitatie=info_invitatie,   # obiect, nu queryset
                confirmare=confirmare,
                nume=nume,
                prenume=prenume,
                numar_persoane=numar_persoane,
                mesaj=mesaj  # opțional; poate fi gol
            )
            messages.success(request, "Mulțumim! Ți-am înregistrat răspunsul.")
            # PRG: reîncărcăm aceeași pagină pentru a evita re-submit la refresh
            return redirect(
                "afisare_invitatie",
                user_id=user_id,
                nume_mireasa=nume_mireasa,
                nume_mire=nume_mire,
                data_nunti=data_nunti
            )

    # 4) GET (sau POST cu erori): randăm
    return render(
        request,
        f"modele/{info_invitatie.sablon}",
        {
            "obj": info_invitatie,
            "is_preview": False,
        },
    )


@login_required
def invitatiile_mele(request):
    """
    Listă simplă cu TOATE invitațiile user-ului curent.
    Poți edita/șterge fiecare după rutele tale existente sau doar să le vezi detaliile.
    """
    invitatii = Invitatie.objects.filter(owner=request.user).order_by('-created_at')
    return render(request, "invitatiile_mele.html", {"invitatii": invitatii})


@login_required
def raspunsurile_mele(request):
    """
    O singură pagină care arată TOATE răspunsurile (RSVP) primite
    pentru TOATE invitațiile deținute de userul curent.
    """
    raspunsuri = (
        Raspunsuri.objects
        .filter(invitatie__owner=request.user)
        .select_related("invitatie")
        .order_by("-created_at")
    )
    return render(request, "raspunsurile_mele.html", {"raspunsuri": raspunsuri})



@login_required
def invitatiile_mele(request):
    qs = (
        Invitatie.objects
        .filter(owner=request.user)
        .annotate(
            confirmed_people=Sum(
                Case(
                    When(raspunsuri__confirmare=True, then='raspunsuri__numar_persoane'),
                    default=0,
                    output_field=IntegerField(),
                )
            )
        )
    )

    # ---- Filtre opționale (GET) ----
    q = (request.GET.get('q') or '').strip()
    if q:
        qs = qs.filter(
            Q(prenume_mireasa__icontains=q) |
            Q(prenume_mire__icontains=q) |
            Q(nume_mireasa__icontains=q) |
            Q(nume_mire__icontains=q) |
            Q(link_personalizat__icontains=q) |
            Q(oras__icontains=q)
        )

    status = (request.GET.get('status') or '').strip()
    if status == 'live':
        qs = qs.filter(rsvp_activ=True)
    elif status == 'draft':
        qs = qs.filter(rsvp_activ=False)

    sort = (request.GET.get('sort') or '').strip() or '-created_at'
    if sort not in ['-created_at', 'data_nunti', '-confirmed_people']:
        sort = '-created_at'
    qs = qs.order_by(sort)

    return render(request, "invitatiile_mele.html", {
        "invitatii": qs,
    })

# core/views.py
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Case, When, IntegerField, Count, Q
from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils.timezone import localtime
import csv

from core.models import Invitatie, Raspunsuri

@login_required
def raspunsurile_mele(request):
    # ---- Add manual (POST) ----
    if request.method == "POST":
        invitatie_id = request.POST.get("invitatie_id")
        inv = get_object_or_404(Invitatie, id=invitatie_id, owner=request.user)

        confirm_raw = (request.POST.get("confirmare") or "").strip().lower()
        confirm_map = {"da": True, "nu": False, "true": True, "false": False, "1": True, "0": False}
        confirmare = confirm_map.get(confirm_raw, True)

        nume = (request.POST.get("nume") or "").strip()
        prenume = (request.POST.get("prenume") or "").strip()
        nr_raw = (request.POST.get("numar_persoane") or "").strip()
        mesaj = (request.POST.get("mesaj") or "").strip()

        try:
            numar_persoane = max(1, int(nr_raw))
        except (TypeError, ValueError):
            numar_persoane = 1

        if nume and prenume:
            Raspunsuri.objects.create(
                invitatie=inv,
                confirmare=confirmare,
                nume=nume,
                prenume=prenume,
                numar_persoane=numar_persoane,
                mesaj=mesaj
            )
            return redirect("raspunsurile_mele")

    # ---- Base queryset ----
    invitatii = Invitatie.objects.filter(owner=request.user).order_by("-created_at")
    qs = (
        Raspunsuri.objects
        .filter(invitatie__owner=request.user)
        .select_related("invitatie")
        .order_by("-created_at")
    )

    # ---- Filters ----
    q = (request.GET.get("q") or "").strip()
    if q:
        qs = qs.filter(
            Q(nume__icontains=q) |
            Q(prenume__icontains=q) |
            Q(mesaj__icontains=q) |
            Q(invitatie__prenume_mireasa__icontains=q) |
            Q(invitatie__prenume_mire__icontains=q)
        )

    status = (request.GET.get("status") or "").strip()
    if status == "confirmat":
        qs = qs.filter(confirmare=True)
    elif status == "nu_vine":
        qs = qs.filter(confirmare=False)

    inv_id = (request.GET.get("inv") or "").strip()
    if inv_id:
        qs = qs.filter(invitatie_id=inv_id)

    sort = (request.GET.get("sort") or "").strip() or "-created_at"
    if sort not in ["-created_at", "nume", "-numar_persoane"]:
        sort = "-created_at"
    qs = qs.order_by(sort)

    # ---- KPIs (estimate_total e placeholder; pune-ți o valoare reală din setări/profil) ----
    estimate_total = 120
    agg_confirmed = qs.aggregate(
        confirmed_people=Sum(
            Case(
                When(confirmare=True, then="numar_persoane"),
                default=0,
                output_field=IntegerField(),
            )
        ),
        declined_count=Count(Case(When(confirmare=False, then=1), output_field=IntegerField()))
    )
    confirmed_people = agg_confirmed["confirmed_people"] or 0
    declined_count = agg_confirmed["declined_count"] or 0
    confirmed_pct = round(confirmed_people * 100 / estimate_total) if estimate_total else 0
    declined_pct = round(declined_count * 100 / estimate_total) if estimate_total else 0
    no_reply = max(0, estimate_total - (confirmed_people + declined_count))
    no_reply_pct = round(no_reply * 100 / estimate_total) if estimate_total else 0

    # last 7 days (rapid): putem filtra după created_at în ultimele 7 zile
    from django.utils import timezone
    from datetime import timedelta
    now = timezone.now()
    last7 = Raspunsuri.objects.filter(invitatie__owner=request.user, created_at__gte=now - timedelta(days=7)).count()

    # ---- Export CSV ----
    if (request.GET.get("export") or "").lower() == "csv":
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="raspunsuri.csv"'
        writer = csv.writer(response)
        writer.writerow(["Nume", "Prenume", "Confirmare", "Persoane", "Mesaj", "Data", "Invitație"])
        for r in qs:
            writer.writerow([
                r.nume,
                r.prenume,
                "DA" if r.confirmare else "NU",
                r.numar_persoane,
                r.mesaj,
                localtime(r.created_at).strftime("%d.%m.%Y %H:%M"),
                str(r.invitatie),
            ])
        return response

    context = {
        "invitatii": invitatii,
        "raspunsuri": qs,
        "estimate_total": estimate_total,
        "confirmed_people": confirmed_people,
        "confirmed_pct": confirmed_pct,
        "declined_count": declined_count,
        "declined_pct": declined_pct,
        "no_reply": no_reply,
        "no_reply_pct": no_reply_pct,
        "last7": last7,
        "now_str": localtime(now).strftime("%d.%m.%Y %H:%M"),
    }
    return render(request, "raspunsurile_mele.html", context)

# core/views.py
from django.shortcuts import render, get_object_or_404
from core.models import Invitatie
from uuid import UUID

def invitatie_publica_by_slug(request, slug_or_id: str):
    """
    Permite accesul la invitație prin:
    - slug personalizat (link_personalizat) SAU
    - UUID (id) – fallback garantat
    """
    inv = Invitatie.objects.filter(link_personalizat=slug_or_id).first()
    if not inv:
        # încercăm ca UUID
        try:
            _ = UUID(slug_or_id)
            inv = get_object_or_404(Invitatie, id=slug_or_id)
        except ValueError:
            inv = None

    if not inv:
        # poți randă o pagină 404 personalizată, dacă vrei
        return render(request, "404.html", status=404)

    redirect_response = _process_rsvp_submission(
        request,
        inv,
        "inv_publica",
        {"slug_or_id": slug_or_id},
    )
    if redirect_response:
        return redirect_response

    # randăm layout-ul invitației setat în DB
    template_url = f"modele/{inv.sablon}"
    return render(
        request,
        template_url,
        {
            "obj": inv,
            "is_preview": False,
        },
    )

