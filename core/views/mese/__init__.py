"""
Planul de mese: pagina de organizare, API-ul de salvare, exportul PDF.
Re-exportă view-urile, ca `from .mese import ...` din views/__init__.py să rămână simplu.
"""
from .pagina import (  # noqa: F401
    organizare_mese_viewer,
    organizare_mese_api,
)
from .export import (  # noqa: F401
    mese_export_pdf,
)
