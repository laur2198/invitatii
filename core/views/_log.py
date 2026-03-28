"""
Helper pentru logarea activității colaboratorilor (Faza 6.4).
Apeluri: log_activity(invitation, user, action, detail="")
"""
from core.models import ActivityLog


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
    except Exception:
        pass  # Log never breaks the main flow
