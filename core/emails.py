"""
Fiori Uniti — email helpers centralizate
Toate email-urile trimise din aplicație trec prin funcțiile de aici.
"""
import logging
from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags

logger = logging.getLogger('core')


def _send(subject: str, template: str, context: dict, recipient: str) -> bool:
    """Trimite un email HTML + text plain. Returnează True dacă a reușit."""
    try:
        context.setdefault('SITE_URL', getattr(settings, 'SITE_URL', ''))
        context.setdefault('SUPPORT_WHATSAPP_LINK', '')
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
        logger.info("Email trimis: %s → %s", subject, recipient)
        return True
    except Exception as exc:
        logger.error("Eroare trimitere email '%s' → %s: %s", subject, recipient, exc)
        return False


# ─────────────────────────────────────────────────────────────────────────────

def send_welcome_email(user) -> bool:
    """Email de bun venit după înregistrare."""
    return _send(
        subject="Bun venit la Fiori Uniti!",
        template="emails/welcome.html",
        context={"user": user},
        recipient=user.email,
    )


def send_rsvp_notification(invitation, raspuns) -> bool:
    """Notificare organizator: a venit un nou RSVP."""
    owner = invitation.owner
    if not owner.email:
        return False
    return _send(
        subject="Răspuns nou la invitația «{}»".format(invitation.titlu_eveniment or str(invitation)),
        template="emails/rsvp_notification.html",
        context={"invitation": invitation, "raspuns": raspuns, "owner": owner},
        recipient=owner.email,
    )


def send_gallery_upload_notification(invitation, uploader_name: str) -> bool:
    """Notificare organizator: o fotografie nouă a fost adăugată în galerie."""
    owner = invitation.owner
    if not owner.email:
        return False
    return _send(
        subject="Fotografie nouă în galeria evenimentului «{}»".format(invitation.titlu_eveniment or str(invitation)),
        template="emails/gallery_upload.html",
        context={"invitation": invitation, "uploader_name": uploader_name, "owner": owner},
        recipient=owner.email,
    )


def send_collaborator_invite(collab, accept_url: str, inviter_name: str) -> bool:
    """Invitație colaborare eveniment."""
    return _send(
        subject=f"Invitație colaborare — {collab.invitation.titlu_eveniment or 'eveniment'}",
        template="emails/collaborator_invite.html",
        context={"collab": collab, "accept_url": accept_url, "inviter_name": inviter_name},
        recipient=collab.email,
    )


def send_payment_receipt(purchase, user) -> bool:
    """Confirmare plată + receipt."""
    return _send(
        subject=f"Confirmare plată — {purchase.plan.name}",
        template="emails/payment_receipt.html",
        context={"purchase": purchase, "user": user, "plan": purchase.plan},
        recipient=user.email,
    )


def send_first_view_notification(invitation) -> bool:
    """Notificare organizator: invitația a fost deschisă pentru prima dată."""
    owner = invitation.owner
    if not owner.email:
        return False
    slug = invitation.link_personalizat or str(invitation.id)
    return _send(
        subject="Invitația ta a fost deschisă pentru prima dată!",
        template="emails/first_view_notification.html",
        context={
            "invitation": invitation,
            "owner": owner,
            "public_url": f"/inv/{slug}/",
            "stats_url": f"/invitatie/{invitation.id}/statistici/",
        },
        recipient=owner.email,
    )


def send_account_deletion_confirmation(user) -> bool:
    """Confirmare că datele au fost șterse."""
    if not user.email:
        return False
    return _send(
        subject="Contul tău Fiori Uniti a fost șters",
        template="emails/account_deleted.html",
        context={"user": user},
        recipient=user.email,
    )
