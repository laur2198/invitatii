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
    galerie_landing,
    despre_viewer,
    blog_viewer,
    blog_articol_viewer,
)

# Authentication
from .autentificare import (
    register_viewer,
    login_viewer,
)

# Invitations / catalog / templates
from .invitatie import (
    catalog_viewer,
    InvitatieCreateView,
    InvitatieDeleteView,
    afisare_model,
    sablon_viewer,
    CreateViewInfo,
    invitatiile_mele,
    invitatie_hub,
    invitatie_publica_by_slug,
    invitatie_autosave,
)

# RSVP
from .rsvp import (
    raspunsurile_mele,
    rsvp_confirmare,
    delete_raspuns,
    edit_raspuns,
    toggle_present,
)

# Grupuri
from .invitati.grupuri import (
    grupuri_dashboard,
    grup_detail,
    raspuns_toggle_grup,
)

# WhatsApp generator
from .invitati.whatsapp import whatsapp_generator

# Dashboard
from .dashboard import (
    dashboard_viewer,
    set_active_invitation,
)

# Notificări in-app
from .notificari import (
    notificari_api,
    notificari_viewer,
    notificare_citita,
    notificari_toate_citite,
)

# Budget
from .buget import (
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
from .mese import (
    organizare_mese_viewer,
    organizare_mese_api,
    mese_export_pdf,
)

# Gallery
from .galerie import (
    galerie_foto_viewer,
    galerie_publica_viewer,
    galerie_publica_message_api,
    galerie_publica_access_api,
    galerie_publica_media_api,
    galerie_publica_upload_api,
    galerie_publica_guest_upload_api,
    galerie_moderare_api,
    galerie_auto_approve_api,
    galerie_pending_api,
    galerie_cerere_stergere_api,
    galerie_cerere_stergere_procesa_api,
    galerie_cereri_stergere_list_api,
    galerie_guestbook_api,
    galerie_guestbook_modereaza_api,
    galerie_qr_view,
    galerie_statistici_view,
    galerie_download_zip_owner,
    galerie_download_zip_guest,
    galerie_guestbook_print,
)

# Collaborators
from .colaboratori import (
    colaboratori_viewer,
    colaborator_invita,
    colaborator_schimba_rol,
    colaborator_sterge,
    colaborator_accepta,
    colaborator_perms_api,
    activitate_log,
)

# Account
from .cont import (
    cont_setari,
    cont_sterge,
    cont_export_date,
    onboarding_done,
)

# Billing / Stripe
from .plati import (
    preturi_viewer,
    stripe_create_checkout,
    stripe_success,
    stripe_cancel,
    stripe_webhook,
    plati_viewer,
    factura_download,
    plati_retrimite_bon,
)

# Support
from .suport import (
    suport_viewer,
    suport_articol,
    suport_articol_rating,
)

# Statistics
from .statistici.invitatie import (
    invitatie_statistici,
)

# Exports
from .invitatie.export import (
    export_jpg,
    export_pdf,
)

# SaaS Admin
from .admin_intern import (
    saas_admin,
)

# Checklist (5.3)
from .checklist import (
    checklist_viewer,
    checklist_task_create,
    checklist_task_edit,
    checklist_generate_suggestions,
    checklist_reorder,
)

# Timeline (5.4)
from .desfasurator import (
    timeline_viewer,
    timeline_moment_create,
    timeline_moment_edit,
    timeline_export_pdf,
    timeline_public,
)

# DJ Playlist (7.1)
from .playlist import (
    playlist_public_api,
    playlist_sugestie_api,
    playlist_vot_api,
    playlist_dashboard,
    playlist_sterge_api,
    playlist_export_csv,
    playlist_export_pdf,
)

# Sondaje (7.2)
from .sondaje import (
    sondaje_dashboard,
    sondaj_create,
    sondaj_edit,
    sondaj_raspunde_api,
    sondaj_public_api,
    sondaje_export_csv,
    sondaje_export_pdf,
)

# eCard (7.3)
from .ecard import (
    ecard_editor,
    ecard_save_api,
    ecard_public,
    ecard_broadcast_api,
)

# Dar digital (7.4)
from .dar_digital import (
    dar_digital_dashboard,
    dar_digital_config_api,
    dar_digital_public,
    dar_digital_create_intent,
    dar_digital_webhook,
)

# Wishlist (7.5)
from .wishlist import (
    wishlist_dashboard,
    wishlist_produs_create,
    wishlist_produs_edit,
    wishlist_public_api,
    wishlist_rezerva_api,
    wishlist_fetch_url_api,
)

# Transport & Cazare (5.5)
from .transport import (
    transport_viewer,
    transport_save_api,
    hotel_create_api,
    hotel_edit_api,
    transport_public,
)

# Generator etichete (5.6)
from .etichete import (
    etichete_preview,
    etichete_pdf,
)

# Statistici complete (8.1)
from .statistici.extinse import stats_dashboard

# Raport post-eveniment (8.2)
from .raport import raport_eveniment

# Budget extras (5.2)
from .buget import budget_export_pdf
