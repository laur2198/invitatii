"""
Fiori Uniti — email helpers centralizate
Toate email-urile trimise din aplicație trec prin funcțiile de aici.
"""
import logging
import re
from smtplib import SMTPException

from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils.html import strip_tags

logger = logging.getLogger('core')


def url_site(ruta: str, *args, query: str = "", **kwargs) -> str:
    """URL ABSOLUT pentru emailuri: SITE_URL + ruta. Un link relativ într-un email nu duce nicăieri."""
    return settings.SITE_URL.rstrip("/") + reverse(ruta, args=args or None, kwargs=kwargs or None) + query


def _context_comun() -> dict:
    cifre = re.sub(r"\D", "", getattr(settings, "SUPPORT_WHATSAPP_NUMBER", "") or "")
    return {
        "SITE_URL": settings.SITE_URL.rstrip("/"),
        "SUPPORT_WHATSAPP_LINK": f"https://wa.me/{cifre}" if cifre else "",
        "suport_url": url_site("suport"),
        "contact_url": url_site("contact"),
    }


def _send(subject: str, template: str, context: dict, recipient: str, ridica: bool = False) -> bool:
    """Trimite un email HTML + text plain. Returnează True dacă a reușit.
    `ridica=True` (task-urile Celery): erorile de transport (SMTP, rețea) sunt ridicate, ca task-ul să
    reîncerce; erorile de șablon nu se reîncearcă (ar pica la fel)."""
    if not recipient:
        return False
    try:
        context = {**_context_comun(), **context}
        html_body = render_to_string(template, context)
        text_body = strip_tags(html_body)
        send_mail(
            subject=subject,
            message=text_body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient],
            html_message=html_body,
            fail_silently=False,
        )
        logger.info("Email trimis: %s", subject)  # fără destinatar în log (GDPR)
        return True
    except (SMTPException, OSError):
        logger.exception("Eroare de transport la emailul '%s'", subject)
        if ridica:
            raise
        return False
    except Exception:  # template / date — emailul nu trebuie să blocheze fluxul care l-a declanșat
        logger.exception("Eroare trimitere email '%s'", subject)
        return False


# ─────────────────────────────────────────────────────────────────────────────

def send_welcome_email(user, ridica: bool = False) -> bool:
    """Email de bun venit după înregistrare."""
    return _send(
        subject="Bun venit la Fiori Uniti!",
        template="emails/welcome.html",
        context={"user": user, "dashboard_url": url_site("dashboard")},
        recipient=user.email,
        ridica=ridica,
    )


def send_rsvp_notification(invitation, raspuns, ridica: bool = False) -> bool:
    """Notificare organizator: a venit un nou RSVP."""
    owner = invitation.owner
    if not owner or not owner.email:
        return False
    return _send(
        subject=f"Răspuns nou la invitația «{invitation.titlu_eveniment or str(invitation)}»",
        template="emails/rsvp_notification.html",
        context={"invitation": invitation, "raspuns": raspuns, "owner": owner,
                 "raspunsuri_url": url_site("raspunsurile_mele", query=f"?inv={invitation.id}")},
        recipient=owner.email,
        ridica=ridica,
    )


def send_collaborator_invite(collab, accept_url: str, inviter_name: str, ridica: bool = False) -> bool:
    """Invitație colaborare eveniment."""
    return _send(
        subject=f"Invitație colaborare — {collab.invitation.titlu_eveniment or 'eveniment'}",
        template="emails/collaborator_invite.html",
        context={"collab": collab, "accept_url": accept_url, "inviter_name": inviter_name},
        recipient=collab.email,
        ridica=ridica,
    )


def send_payment_receipt(purchase, user, ridica: bool = False) -> bool:
    """Confirmare plată + receipt."""
    return _send(
        subject=f"Confirmare plată — {purchase.plan.name}",
        template="emails/payment_receipt.html",
        context={"purchase": purchase, "user": user, "plan": purchase.plan, "plati_url": url_site("plati")},
        recipient=user.email,
        ridica=ridica,
    )


def send_raport_post_eveniment(invitation, user, ridica: bool = False) -> bool:
    """Emailul de după nuntă: raportul + oferta de galerie potrivită pachetului (services/oferte.py).
    Linkurile sunt absolute. Secțiunea de melodii apare doar dacă playlist-ul e activ (flag)."""
    from decimal import Decimal

    from core import features
    from core.models import (
        BudgetCategory,
        ChecklistTask,
        GalleryMedia,
        MelodieSugerate,
        Raspunsuri,
    )
    from core.services import oferte, pachete

    rsvp_qs = Raspunsuri.objects.filter(invitatie=invitation)
    confirmed = rsvp_qs.filter(confirmare=True).count()
    prezenti = rsvp_qs.filter(confirmare=True, is_present=True).count()

    photos = GalleryMedia.objects.filter(invitation=invitation, media_type="photo", approved=True).count()
    videos = GalleryMedia.objects.filter(invitation=invitation, media_type="video", approved=True).count()

    cats = BudgetCategory.objects.filter(event=invitation).prefetch_related("items")
    planificat = sum(c.estimated_total for c in cats) or Decimal("0")
    cheltuit   = sum(c.actual_total    for c in cats) or Decimal("0")

    top_melodii = (MelodieSugerate.objects.filter(invitation=invitation).order_by("-votes")[:5]
                   if features.activ("playlist") else [])
    oferta = oferte.oferta_galerie(invitation)
    are_galerie = pachete.are_functie(invitation, pachete.GALERIE)

    tasks_total = ChecklistTask.objects.filter(invitation=invitation).count()
    tasks_done  = ChecklistTask.objects.filter(invitation=invitation, completed=True).count()

    return _send(
        subject=f"Raport eveniment — {invitation.titlu_eveniment or 'evenimentul tău'}",
        template="emails/raport_post_eveniment.html",
        context={
            "invitation": invitation,
            "user": user,
            "confirmed": confirmed,
            "prezenti": prezenti,
            "photos": photos,
            "videos": videos,
            "planificat": planificat,
            "cheltuit": cheltuit,
            "top_melodii": top_melodii,
            "tasks_done": tasks_done,
            "tasks_total": tasks_total,
            "raport_url": url_site("raport_eveniment", query=f"?inv={invitation.id}"),
            "oferta_galerie": oferta,
            "oferta_url": url_site("preturi", query=f"?inv={invitation.id}"),
            "galerie_url": url_site("galerie_foto", query=f"?inv={invitation.id}") if are_galerie else "",
        },
        recipient=user.email,
        ridica=ridica,
    )


SUBIECTE_PASTRARE = {
    "11_luni": "Galeria nunții rămâne online încă o lună — descarcă pozele",
    "14_zile": "Mai sunt 2 săptămâni ca să descarci galeria nunții",
    "2_zile": "Ultimele zile: descarcă acum galeria nunții",
}


def send_pastrare_galerie(invitation, user, tip: str, ridica: bool = False) -> bool:
    """Reminderele de păstrare a galeriei (services/pastrare_galerie.py): data dispariției + link direct spre ZIP."""
    from core.models import GalleryMedia
    from core.services.pastrare_galerie import data_disparitiei

    media = GalleryMedia.objects.filter(invitation=invitation)
    return _send(
        subject=SUBIECTE_PASTRARE[tip],
        template="emails/pastrare_galerie.html",
        context={
            "invitation": invitation,
            "user": user,
            "tip": tip,
            "poze": media.filter(media_type="photo").count(),
            "clipuri": media.filter(media_type="video").count(),
            "data_disparitiei": data_disparitiei(invitation),
            "zip_url": url_site("galerie_download_zip", pk=invitation.pk),
            "galerie_url": url_site("galerie_foto", query=f"?inv={invitation.id}"),
        },
        recipient=user.email,
        ridica=ridica,
    )


def send_ecard_broadcast(invitation, config: dict) -> int:
    """Trimite eCard mulțumire la toți invitații confirmați cu email.
    Returnează numărul de email-uri trimise cu succes."""
    from core.models import Raspunsuri
    recipients = Raspunsuri.objects.filter(
        invitatie=invitation,
        confirmare=True,
    ).exclude(email="").values_list("email", "nume")

    sent = 0
    for email, nume in recipients:
        ok = _send(
            subject=f"Un mesaj special pentru tine — {invitation.titlu_eveniment or 'evenimentul nostru'}",
            template="emails/ecard_broadcast.html",
            context={
                "invitation": invitation,
                "config": config,
                "guest_name": nume,
                "ecard_url": url_site("ecard_public", slug_or_id=invitation.link_personalizat or str(invitation.id)),
            },
            recipient=email,
        )
        if ok:
            sent += 1
    return sent


def send_account_deletion_confirmation(user, ridica: bool = False) -> bool:
    """Confirmare că datele au fost șterse."""
    if not user.email:
        return False
    return _send(
        subject="Contul tău Fiori Uniti a fost șters",
        template="emails/account_deleted.html",
        context={"user": user},
        recipient=user.email,
        ridica=ridica,
    )
