"""Receptori de semnale (conectați în CoreConfig.ready)."""
from allauth.account.signals import user_signed_up
from django.db.models.signals import post_save, pre_save

from core.models import Invitatie, Profile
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


def _retine_data_veche(sender, instance, **kwargs):
    """S4: data de referință dinainte de salvare (toate căile — editor, autosave, admin — trec prin save)."""
    if instance._state.adding or not instance.pk:
        instance._data_referinta_veche = None
        return
    vechi = sender.all_objects.filter(pk=instance.pk).values("data_nunti", "data_estimata").first() or {}
    instance._data_referinta_veche = vechi.get("data_nunti") or vechi.get("data_estimata")


def _recalculeaza_checklist(sender, instance, created, **kwargs):
    """S4: data s-a schimbat (estimată → exactă, sau mutată) → termenele sarcinilor generate și nebifate."""
    if created or getattr(instance, "_data_referinta_veche", None) == instance.data_referinta:
        return
    from core.services.checklist import recalculeaza
    recalculeaza(instance)


def conecteaza():
    user_signed_up.connect(cont_social_nou, dispatch_uid="core.cont_social_nou")
    pre_save.connect(_retine_data_veche, sender=Invitatie, dispatch_uid="core.checklist_data_veche")
    post_save.connect(_recalculeaza_checklist, sender=Invitatie, dispatch_uid="core.checklist_recalculare")
