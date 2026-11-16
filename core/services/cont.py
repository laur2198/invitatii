"""
Ștergerea contului (B11): anonimizare, nu ștergere în cascadă.

- Plățile (Purchase) rămân — obligație fiscală — cu numele și emailul clientului
  păstrate pe plată, dar fără legătură cu contul.
- Invitațiile proprii (inclusiv cele șterse „soft”) se șterg imediat, cu tot cu fișierele
  (poze invitație, galerie, bonuri din buget).
- Userul rămâne ca rând anonim, ca să nu șteargă în cascadă ce a urcat în galeriile
  altor cupluri; nu se mai poate autentifica.
- Sesiunile se închid, conturile sociale și adresele de email (allauth) se șterg,
  colaborările la invitațiile altora dispar, iar la final pleacă emailul de confirmare.
"""
import logging
import secrets
from types import SimpleNamespace

from allauth.account.models import EmailAddress
from allauth.socialaccount.models import SocialAccount
from django.conf import settings
from django.contrib.sessions.models import Session
from django.db import models, transaction
from django.utils import timezone

from core.models import (
    ActivityLog,
    BudgetItem,
    EventCollaborator,
    GalleryMedia,
    Invitatie,
    Notificare,
    Profile,
    Purchase,
)
from core.services.utilizator import nume_afisat
from core.tasks import email_cont_sters, programeaza

logger = logging.getLogger(__name__)

NUME_ANONIM = "Cont șters"


def _fisiere_invitatie(inv):
    """Toate fișierele legate de o invitație: pozele ei, galeria, bonurile din buget."""
    fisiere = [
        getattr(inv, camp.name) for camp in Invitatie._meta.fields
        if isinstance(camp, models.FileField)
    ]
    for m in GalleryMedia.toate.filter(invitation=inv):  # inclusiv cele în procesare și variantele web
        fisiere += [f for f in (m.file, m.fisier_web) if f]
    fisiere += [b.attachment for b in BudgetItem.objects.filter(category__event=inv)]
    return [(f.storage, f.name) for f in fisiere if f]


def _sterge_fisierele_dupa_commit(fisiere):
    """Fișierele se șterg doar dacă tranzacția reușește (altfel datele ar rămâne fără poze)."""
    def sterge():
        for storage, nume in fisiere:
            try:
                storage.delete(nume)
            except Exception:  # un fișier lipsă nu trebuie să oprească restul
                logger.exception("Ștergere cont: fișier neșters (%s)", type(storage).__name__)
    transaction.on_commit(sterge)


def _pastreaza_platile(user):
    nume = nume_afisat(user)
    for purchase in Purchase.objects.filter(user=user):
        purchase.client_nume = purchase.client_nume or nume
        purchase.client_email = purchase.client_email or user.email
        purchase.user = None
        purchase.save(update_fields=["client_nume", "client_email", "user"])


def _sterge_invitatiile_proprii(user):
    fisiere = []
    for inv in Invitatie.all_objects.filter(owner=user):
        fisiere += _fisiere_invitatie(inv)
        inv.delete()
    return fisiere


def _scoate_din_colaborari(user):
    """Colaborările la invitațiile altora + invitațiile de colaborare încă neacceptate."""
    filtru = models.Q(user=user)
    if user.email:
        filtru |= models.Q(email__iexact=user.email, user__isnull=True)
    EventCollaborator.objects.filter(filtru).delete()


def _anonimizeaza_urmele_ramase(user):
    """Ce rămâne la alții (galerie, jurnal de activitate) nu mai poartă datele userului."""
    GalleryMedia.toate.filter(owner=user).update(uploader_name="", uploader_email="")  # și cele în procesare
    ActivityLog.objects.filter(user=user).update(user=None, user_name=NUME_ANONIM)


def _anonimizeaza_profilul(user):
    fisiere = []
    profil = Profile.objects.filter(user=user).first()
    if profil:
        if profil.avatar:
            fisiere.append((profil.avatar.storage, profil.avatar.name))
        profil.nume = profil.prenume = profil.email = profil.phone = ""
        profil.avatar = None
        profil.save()
    return fisiere


def _anonimizeaza_userul(user):
    user.username = f"sters-{user.pk}-{secrets.token_hex(4)}"
    user.email = user.first_name = user.last_name = ""
    user.is_active = False
    user.set_unusable_password()  # invalidează și hash-ul de sesiune
    user.save()


def _inchide_sesiunile(user):
    """Șterge sesiunile din DB ale userului (motorul implicit de sesiuni)."""
    if settings.SESSION_ENGINE != "django.contrib.sessions.backends.db":
        # Alt motor: sesiunile rămase sunt oricum invalide (parolă inutilizabilă + is_active=False).
        return
    cheie = str(user.pk)
    for sesiune in Session.objects.filter(expire_date__gt=timezone.now()).iterator():
        if sesiune.get_decoded().get("_auth_user_id") == cheie:
            sesiune.delete()


def anonimizeaza_cont(user):
    """Șterge contul conform B11. Emailul de confirmare pleacă după commit."""
    destinatar = SimpleNamespace(email=user.email)  # emailul se golește la anonimizare
    with transaction.atomic():
        _pastreaza_platile(user)
        fisiere = _sterge_invitatiile_proprii(user)
        _scoate_din_colaborari(user)
        _anonimizeaza_urmele_ramase(user)
        SocialAccount.objects.filter(user=user).delete()
        EmailAddress.objects.filter(user=user).delete()
        Notificare.objects.filter(user=user).delete()
        fisiere += _anonimizeaza_profilul(user)
        _anonimizeaza_userul(user)
        _inchide_sesiunile(user)
        _sterge_fisierele_dupa_commit(fisiere)
        programeaza(email_cont_sters, destinatar.email)  # după commit, în fundal
    logger.info("Cont anonimizat: user_id=%s", user.pk)
