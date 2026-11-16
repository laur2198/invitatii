"""Task-uri Celery: emailuri în fundal (cu reîncercare) și programările de pe beat (proiect/settings/cozi.py).

Task-urile primesc id-uri, nu obiecte (serializare JSON) și se programează după commit-ul tranzacției
(`programeaza`), ca worker-ul să găsească rândul salvat. Fără broker (dev/teste) rulează sincron.
"""
from smtplib import SMTPException
from types import SimpleNamespace

from celery import shared_task
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import transaction

from core import emails

REINCERCARE = {"autoretry_for": (SMTPException, OSError), "retry_backoff": 60, "retry_backoff_max": 1800,
               "retry_jitter": True, "max_retries": 5}


def programeaza(task, *args) -> None:
    transaction.on_commit(lambda: task.delay(*args))


@shared_task(**REINCERCARE)
def email_bun_venit(user_id: int) -> bool:
    user = get_user_model().objects.filter(pk=user_id).first()
    return bool(user) and emails.send_welcome_email(user, ridica=True)


@shared_task(**REINCERCARE)
def email_rsvp_nou(raspuns_id: int) -> bool:
    from core.models import Raspunsuri
    raspuns = Raspunsuri.objects.select_related("invitatie__owner").filter(pk=raspuns_id).first()
    return bool(raspuns) and emails.send_rsvp_notification(raspuns.invitatie, raspuns, ridica=True)


@shared_task(**REINCERCARE)
def email_bon_plata(purchase_id: int) -> bool:
    from core.models import Purchase
    purchase = Purchase.objects.select_related("plan", "user").filter(pk=purchase_id).first()
    if not purchase or not purchase.user:
        return False
    return emails.send_payment_receipt(purchase, purchase.user, ridica=True)


@shared_task(**REINCERCARE)
def email_colaborator(collab_id: int, accept_url: str, inviter_name: str) -> bool:
    from core.models import EventCollaborator
    collab = EventCollaborator.objects.select_related("invitation").filter(pk=collab_id).first()
    return bool(collab) and emails.send_collaborator_invite(collab, accept_url, inviter_name, ridica=True)


@shared_task(**REINCERCARE)
def email_cont_sters(email: str) -> bool:
    """Primește adresa, nu userul: după anonimizare contul nu mai are email."""
    return emails.send_account_deletion_confirmation(SimpleNamespace(email=email), ridica=True)


@shared_task(**REINCERCARE)
def email_brut(mesaj: dict) -> bool:
    """Un email deja compus (ex. de allauth: confirmarea adresei), trimis în fundal."""
    from django.core.mail import EmailMultiAlternatives
    email = EmailMultiAlternatives(mesaj["subiect"], mesaj["corp"], mesaj["de_la"], mesaj["catre"],
                                   alternatives=[tuple(a) for a in mesaj.get("alternative", [])])
    email.content_subtype = mesaj.get("tip", "plain")
    return email.send() == 1


@shared_task(**REINCERCARE)
def email_raport_post_eveniment(invitatie_id) -> bool:
    from core.models import Invitatie
    inv = Invitatie.objects.select_related("owner").filter(pk=invitatie_id).first()
    if inv is None or inv.owner is None:
        return False
    return emails.send_raport_post_eveniment(inv, inv.owner, ridica=True)


@shared_task(**REINCERCARE)
def email_pastrare_galerie(invitatie_id, tip: str) -> bool:
    from core.models import Invitatie
    inv = Invitatie.objects.select_related("owner").filter(pk=invitatie_id).first()
    if inv is None or inv.owner is None:
        return False
    return emails.send_pastrare_galerie(inv, inv.owner, tip, ridica=True)


@shared_task
def pastrare_galerie() -> dict:
    """Beat, zilnic: galeria se păstrează 12 luni de la nuntă — remindere, marcare, ștergere după grație."""
    from core.services.pastrare_galerie import ruleaza
    return ruleaza()


@shared_task
def rapoarte_post_eveniment() -> dict:
    """Beat, zilnic: emailul de după nuntă pentru invitațiile cu nunta acum 1–2 zile (o singură dată)."""
    from core.services.rapoarte import trimite_rapoarte
    return trimite_rapoarte()


@shared_task(autoretry_for=(OSError,), retry_backoff=30, max_retries=3)
def proceseaza_media(media_id: int) -> str:
    """S8: validează fișierul după conținut și generează varianta web; abia apoi apare în galerie."""
    from core.models import GalleryMedia
    from core.services.galerie_procesare import proceseaza
    media = GalleryMedia.toate.filter(pk=media_id).first()
    return proceseaza(media) if media else "lipsa"


@shared_task
def curata_uploaduri_abandonate() -> int:
    """Beat, zilnic: uploadurile directe în R2 neconfirmate de peste 24 h (obiect + rând; eliberează cota)."""
    from core.services.galerie_direct import curata_abandonate
    return curata_abandonate()


@shared_task
def curata_sesiuni() -> None:
    call_command("clearsessions")
