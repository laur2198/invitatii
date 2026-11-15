"""
Colaboratori: gestionare (invitare, roluri, permisiuni, acceptare) și jurnalul de activitate.
Re-exportă view-urile, ca `from .colaboratori import ...` din views/__init__.py să rămână simplu.
"""
from .activitate import (  # noqa: F401
    activitate_log,
)
from .gestionare import (  # noqa: F401
    colaborator_accepta,
    colaborator_invita,
    colaborator_perms_api,
    colaborator_schimba_rol,
    colaborator_sterge,
    colaboratori_viewer,
)
