"""Receptori de semnale (conectați în CoreConfig.ready)."""
from allauth.account.signals import user_signed_up

from core.models import Profile
from core.services.cont_nou import la_cont_nou


def cont_social_nou(sender, request, user, sociallogin=None, **kwargs):
    """B20: un cont creat prin Google/Facebook primește Profile (onboarding nebifat) și bun venit, ca un
    cont creat din formular. Formularul allauth de înregistrare e redirecționat la al nostru, deci aici
    ajung doar conturile sociale."""
    if sociallogin is None:
        return
    Profile.objects.get_or_create(user=user, defaults={
        "prenume": user.first_name, "nume": user.last_name, "email": user.email, "onboarding_done": False,
    })
    la_cont_nou(user)


def conecteaza():
    user_signed_up.connect(cont_social_nou, dispatch_uid="core.cont_social_nou")
