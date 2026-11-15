"""
Invitația: catalog de șabloane, editor, listă și hub, pagina publică.
Re-exportă view-urile, ca `from .invitatie import ...` din views/__init__.py să rămână simplu.
"""
from .catalog import (  # noqa: F401
    catalog_viewer,
    afisare_model,
    sablon_viewer,
)
from .editor import (  # noqa: F401
    InvitatieCreateView,
    InvitatieDeleteView,
    CreateViewInfo,
    invitatie_autosave,
)
from .lista import (  # noqa: F401
    invitatiile_mele,
    invitatie_hub,
)
from .publica import (  # noqa: F401
    invitatie_publica_by_slug,
)
