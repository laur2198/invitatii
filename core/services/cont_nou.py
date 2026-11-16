"""Servicii: ce primește un cont nou, indiferent de drum (formular sau Google/Facebook)."""
import logging

from core.emails import send_welcome_email
from core.notificari import notifica_bun_venit

logger = logging.getLogger(__name__)


def la_cont_nou(user) -> None:
    """Notificarea in-app și emailul de bun venit. Nu blochează crearea contului dacă eșuează."""
    try:
        notifica_bun_venit(user)
    except Exception:  # notificarea nu trebuie să blocheze înregistrarea
        logger.exception("Notificarea de bun venit a eșuat (user %s)", user.pk)
    send_welcome_email(user)  # _send loghează și înghite erorile SMTP
