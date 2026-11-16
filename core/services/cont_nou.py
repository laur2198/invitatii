"""Servicii: ce primește un cont nou, indiferent de drum (formular sau Google/Facebook)."""
import logging
import secrets

from django.contrib.auth.models import User

from core.notificari import notifica_bun_venit
from core.tasks import email_bun_venit, programeaza

logger = logging.getLogger(__name__)


def username_aleator() -> str:
    """B18: username intern, aleator — nu se cere, nu se afișează și nu conține date personale
    (spre deosebire de unul derivat din email, care ar ajunge în loguri și în admin)."""
    while True:
        candidat = f"u_{secrets.token_hex(8)}"
        if not User.objects.filter(username=candidat).exists():
            return candidat


def la_cont_nou(user) -> None:
    """Notificarea in-app și emailul de bun venit. Nu blochează crearea contului dacă eșuează."""
    try:
        notifica_bun_venit(user)
    except Exception:  # notificarea nu trebuie să blocheze înregistrarea
        logger.exception("Notificarea de bun venit a eșuat (user %s)", user.pk)
    programeaza(email_bun_venit, user.pk)  # în fundal, cu reîncercare la erori SMTP
