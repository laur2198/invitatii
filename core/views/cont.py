"""
Account settings views: profile, delete account, data export.
"""
import json

from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from core.forms import AccountPasswordChangeForm, ProfileInfoForm
from core.models import (
    ActivityLog,
    EventCollaborator,
    GalleryMedia,
    Invitatie,
    Profile,
    Purchase,
    Raspunsuri,
)
from core.services.cont import anonimizeaza_cont
from core.services.verificare_email import email_verificat, trimite_verificare


@login_required
def cont_setari(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)
    profile_form = ProfileInfoForm(
        request.POST or None,
        request.FILES or None,
        instance=profile,
        user=request.user,
    )
    password_form = AccountPasswordChangeForm(user=request.user)

    if request.method == "POST":
        if "save_profile" in request.POST:
            if profile_form.is_valid():
                profile_form.save()
                messages.success(request, "Profilul a fost actualizat.")
                return redirect("cont_setari")
        elif "change_password" in request.POST:
            password_form = AccountPasswordChangeForm(user=request.user, data=request.POST)
            if password_form.is_valid():
                password_form.save()
                from django.contrib.auth import update_session_auth_hash
                update_session_auth_hash(request, password_form.user)
                messages.success(request, "Parola a fost schimbată cu succes.")
                return redirect("cont_setari")

    return render(request, "utilizator/cont_setari.html", {
        "sidebar_active": "cont_setari",
        "profile_form": profile_form,
        "password_form": password_form,
        "profile": profile,
        "email_verificat": email_verificat(request.user),
    })


@login_required
@require_POST
def onboarding_done(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)
    profile.onboarding_done = True
    profile.save(update_fields=["onboarding_done"])
    return JsonResponse({"ok": True})


def _text_confirmare_stergere(user) -> str:
    """B78: ștergerea se confirmă cu emailul (username-ul e generat); cont fără email → „ȘTERGE”."""
    return user.email or "ȘTERGE"


@login_required
def cont_sterge(request):
    if request.method == "POST":
        confirm = request.POST.get("confirm_delete", "").strip()
        if confirm.lower() != _text_confirmare_stergere(request.user).lower():
            messages.error(request, "Textul introdus nu corespunde. Contul nu a fost șters.")
            return redirect("cont_setari")

        anonimizeaza_cont(request.user)
        logout(request)
        messages.success(
            request,
            "Contul și datele tale au fost șterse. Păstrăm doar evidența plăților, "
            "cât timp ne obligă legislația fiscală.",
        )
        return redirect("home")

    return render(request, "utilizator/cont_sterge.html", {
        "sidebar_active": "cont_setari",
        "text_confirmare": _text_confirmare_stergere(request.user),
    })


@login_required
def cont_export_date(request):
    """Export GDPR — descarcă toate datele utilizatorului ca JSON."""
    user = request.user
    profile = getattr(user, "profile", None)
    invitatii = [
        {
            "id": str(inv.id),
            "titlu_eveniment": inv.titlu_eveniment,
            "data_nunti": inv.data_nunti.isoformat() if inv.data_nunti else None,
            "created_at": inv.created_at.isoformat() if inv.created_at else None,
        }
        for inv in Invitatie.objects.filter(owner=user)
    ]
    raspunsuri = Raspunsuri.objects.filter(
        invitatie__owner=user
    ).values("id", "nume", "prenume", "confirmare", "numar_persoane", "mesaj", "created_at")

    colaborari = EventCollaborator.objects.filter(
        user=user
    ).values("id", "invitation_id", "role", "accepted", "created_at")

    uploaduri_galerie = GalleryMedia.objects.filter(
        owner=user
    ).values("id", "invitation_id", "original_name", "media_type", "caption", "created_at")

    achizitii = Purchase.objects.filter(
        user=user
    ).values("id", "plan_id", "status", "amount", "currency", "created_at", "paid_at")

    activitate = ActivityLog.objects.filter(
        user=user
    ).values("id", "action", "detail", "created_at")

    data = {
        "utilizator": {
            "username": user.username,
            "email": user.email,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "date_joined": user.date_joined.isoformat(),
            "last_login": user.last_login.isoformat() if user.last_login else None,
        },
        "profil": {
            "telefon": profile.phone if profile else "",
            "avatar": profile.avatar.url if (profile and profile.avatar) else None,
        },
        "invitatii": list(invitatii),
        "raspunsuri_primite": list(raspunsuri),
        "colaborari": list(colaborari),
        "uploaduri_galerie": list(uploaduri_galerie),
        "achizitii": list(achizitii),
        "activitate": list(activitate),
    }

    response = HttpResponse(
        json.dumps(data, indent=2, default=str, ensure_ascii=False),
        content_type="application/json; charset=utf-8",
    )
    response["Content-Disposition"] = 'attachment; filename="fioriuniti-datele-mele.json"'
    return response


@login_required
@require_POST
def cont_retrimite_verificare(request):
    """Retrimite linkul de confirmare a emailului (allauth limitează retrimiterile)."""
    if email_verificat(request.user):
        messages.info(request, "Adresa ta de email e deja confirmată.")
    elif trimite_verificare(request, request.user):
        messages.success(request, "Ți-am trimis din nou linkul de confirmare.")
    else:
        messages.error(request, "Adaugă o adresă de email în cont ca să o poți confirma.")
    return redirect("cont_setari")
