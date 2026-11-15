"""
Helper pentru logarea activității colaboratorilor (Faza 6.4).
Apeluri: log_activity(invitation, user, action, detail="")
"""
import logging

from core.models import ActivityLog

logger = logging.getLogger(__name__)


def log_activity(invitation, user, action, detail=""):
    """Înregistrează o acțiune în ActivityLog. Nu ridică excepții."""
    if invitation is None:
        return
    try:
        user_name = ""
        if user:
            user_name = (
                user.get_full_name()
                or user.username
                or user.email
                or ""
            )
        ActivityLog.objects.create(
            invitation=invitation,
            user=user,
            user_name=user_name,
            action=action,
            detail=detail or "",
        )
    except Exception:  # jurnalul nu trebuie să blocheze acțiunea principală
        logger.exception("Jurnal de activitate: înregistrarea %s a eșuat", action)
