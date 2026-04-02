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
    ActivityLog, EventCollaborator, GalleryMedia,
    Invitatie, Profile, Purchase, Raspunsuri,
)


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
    })


@login_required
@require_POST
def onboarding_done(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)
    profile.onboarding_done = True
    profile.save(update_fields=["onboarding_done"])
    return JsonResponse({"ok": True})


@login_required
def cont_sterge(request):
    if request.method == "POST":
        confirm = request.POST.get("confirm_delete", "").strip()
        if confirm != request.user.username:
            messages.error(request, "Numele de utilizator introdus nu corespunde. Contul nu a fost șters.")
            return redirect("cont_setari")

        user = request.user
        # Soft-delete toate invitatiile detinute — pastreaza datele 30 zile
        # inainte ca CASCADE-ul Django sa le stearga fizic odata cu userul.
        for inv in Invitatie.objects.filter(owner=user):
            try:
                inv.soft_delete()
            except Exception:
                pass
        logout(request)
        user.delete()
        messages.success(request, "Contul și toate datele tale au fost șterse definitiv.")
        return redirect("home")

    return render(request, "utilizator/cont_sterge.html", {
        "sidebar_active": "cont_setari",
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
    ).values("id", "action", "description", "created_at")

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
    response["Content-Disposition"] = f'attachment; filename="fioriuniti-datele-mele.json"'
    return response
