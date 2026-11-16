"""Onboarding: primul pas după crearea contului (formular sau Google/Facebook)."""
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.urls import reverse

from core.forms.onboarding import LUNI, OnboardingForm
from core.services import onboarding


@login_required
def onboarding_viewer(request):
    if not onboarding.are_nevoie_de_onboarding(request.user):
        onboarding.marcheaza_terminat(request.user)  # are deja o invitație (colaborator / cont vechi)
        return redirect("dashboard")

    cere_termeni = onboarding.cere_termeni(request.user)
    form = OnboardingForm(request.POST or None, cere_termeni=cere_termeni)
    if request.method == "POST" and form.is_valid():
        invitatie = onboarding.finalizeaza(request.user, form.cleaned_data)
        return redirect(f"{reverse('dashboard')}?inv={invitatie.id}")
    return render(request, "onboarding/onboarding.html", {"form": form, "luni": LUNI})
