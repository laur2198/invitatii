"""Servicii: ce primește un cont nou, indiferent de drum (formular sau Google/Facebook)."""
import logging

from core.notificari import notifica_bun_venit
from core.tasks import email_bun_venit, programeaza

logger = logging.getLogger(__name__)


def la_cont_nou(user) -> None:
    """Notificarea in-app și emailul de bun venit. Nu blochează crearea contului dacă eșuează."""
    try:
        notifica_bun_venit(user)
    except Exception:  # notificarea nu trebuie să blocheze înregistrarea
        logger.exception("Notificarea de bun venit a eșuat (user %s)", user.pk)
    programeaza(email_bun_venit, user.pk)  # în fundal, cu reîncercare la erori SMTP
