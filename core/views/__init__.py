"""
core/views package — re-exports all names referenced by core/urls.py.
"""

# Public pages
from .public import (
    home_viewer,
    terms_viewer,
    privacy_viewer,
    contact_viewer,
    contact_submit_api,
)

# Authentication
from .auth import (
    register_viewer,
    login_viewer,
)

# Invitations / catalog / templates
from .invitations import (
    catalog_viewer,
    InvitatieCreateView,
    InvitatieDeleteView,
    afisare_model,
    sablon_viewer,
    CreateViewInfo,
    invitatiile_mele,
    invitatie_publica_by_slug,
)

# RSVP
from .rsvp import (
    raspunsurile_mele,
    rsvp_confirmare,
)

# Dashboard
from .dashboard import (
    dashboard_viewer,
)

# Budget
from .budget import (
    budget_summary,
    budget_export_summary,
    budget_category_create,
    budget_category_detail,
    budget_category_edit,
    budget_category_delete,
    budget_category_move_up,
    budget_category_move_down,
    budget_export_category,
    budget_item_create,
    budget_item_edit,
    budget_item_delete,
)

# Seating
from .seating import (
    organizare_mese_viewer,
    organizare_mese_api,
)

# Gallery
from .gallery import (
    galerie_foto_viewer,
    galerie_publica_viewer,
    galerie_publica_message_api,
    galerie_publica_access_api,
    galerie_publica_media_api,
    galerie_publica_upload_api,
)

# Collaborators
from .collaborators import (
    colaboratori_viewer,
    colaborator_invita,
    colaborator_schimba_rol,
    colaborator_sterge,
    colaborator_accepta,
)

# Account
from .account import (
    cont_setari,
    cont_sterge,
    cont_export_date,
)

# Billing / Stripe
from .billing import (
    preturi_viewer,
    stripe_create_checkout,
    stripe_success,
    stripe_cancel,
    stripe_webhook,
    plati_viewer,
    factura_download,
)

# Support
from .support import (
    suport_viewer,
    suport_articol,
)

# SaaS Admin
from .admin_saas import (
    saas_admin,
)
