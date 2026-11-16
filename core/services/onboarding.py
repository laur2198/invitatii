"""Servicii: onboarding — un cont nou ajunge cu evenimentul creat și checklist-ul pe luni generat.

Onboarding-ul nu se poate sări (decizie S4): fără invitație, paginile de organizare n-au pe ce lucra.
Excepție: cine are deja acces la o invitație (colaboratorii — nași, părinți, planner — sau conturile vechi)
nu trece prin el.
"""
from django.db import transaction
from django.utils import timezone

from core.models import Invitatie, Profile
from core.services import checklist
from core.services.acces import _get_accessible_events


def profil(user) -> Profile:
    return Profile.objects.get_or_create(user=user, defaults={"email": user.email})[0]


def are_nevoie_de_onboarding(user) -> bool:
    """Doar conturile care n-au terminat onboarding-ul și nu au acces la nicio invitație."""
    if not user.is_authenticated:
        return False
    if profil(user).onboarding_done:
        return False
    return not _get_accessible_events(user).exists()


def cere_termeni(user) -> bool:
    """Conturile Google/Facebook n-au trecut prin formularul nostru: termenii se acceptă aici."""
    return profil(user).termeni_acceptati_la is None


def marcheaza_terminat(user) -> None:
    """Pentru conturile care au deja o invitație (colaboratori, conturi vechi): nu mai e nevoie."""
    Profile.objects.filter(user=user, onboarding_done=False).update(onboarding_done=True)


@transaction.atomic
def finalizeaza(user, date: dict) -> Invitatie:
    """Creează invitația din răspunsurile onboarding-ului și marchează contul ca pornit."""
    invitatie = Invitatie.objects.create(
        owner=user,
        prenume_mireasa=date["prenume_mireasa"],
        prenume_mire=date["prenume_mire"],
        data_nunti=date.get("data_nunti"),
        data_estimata=date.get("data_estimata"),
        oras=date.get("oras", ""),
        total_guests_expected=date.get("total_guests_expected") or 0,
    )
    p = profil(user)
    p.onboarding_done = True
    campuri = ["onboarding_done"]
    if date.get("termeni") and p.termeni_acceptati_la is None:
        p.termeni_acceptati_la = timezone.now()
        campuri.append("termeni_acceptati_la")
    p.save(update_fields=campuri)
    checklist.genereaza(invitatie)  # checklist-ul pe luni, din data exactă sau estimată
    return invitatie
