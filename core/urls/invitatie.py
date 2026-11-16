"""Rute: Invitația: catalog, editor, hub, pagina publică, statistici, export."""
from django.urls import path

from core.views.invitatie.catalog import afisare_model, catalog_viewer, sablon_viewer
from core.views.invitatie.editor import (
    CreateViewInfo,
    InvitatieCreateView,
    InvitatieDeleteView,
    invitatie_autosave,
)
from core.views.invitatie.export import export_jpg, export_pdf
from core.views.invitatie.lista import invitatie_hub, invitatiile_mele
from core.views.invitatie.publica import invitatie_publica_by_slug
from core.views.invitatie.publicare import invitatie_publicare, invitatie_retragere
from core.views.rsvp.public import rsvp_confirmare
from core.views.statistici.invitatie import invitatie_statistici

urlpatterns = [
    # ── Catalog / Șabloane ──────────────────────────────────────────────────
    path('catalog/', catalog_viewer, name='catalog'),
    path('catalog/model/<str:model>/', afisare_model, name='afisare_model'),
    path('catalog/aplica/<str:sablon>/', sablon_viewer, name='sablon'),

    # ── Invitații (CRUD) ─────────────────────────────────────────────────────
    path('invitatie/creare/', InvitatieCreateView.as_view(), name='creare_invitatie'),
    path('invitatie/editare/', CreateViewInfo.as_view(), name='edit'),
    path('invitatie/autosave/', invitatie_autosave, name='invitatie_autosave'),
    path('invitatie/sterge/<uuid:pk>/', InvitatieDeleteView.as_view(), name='sterge_invitatie'),
    path('invitatie/lista/', invitatiile_mele, name='invitatiile_mele'),
    path('invitatie/<uuid:pk>/hub/', invitatie_hub, name='invitatie_hub'),
    path('invitatie/<uuid:pk>/publica/', invitatie_publicare, name='invitatie_publicare'),
    path('invitatie/<uuid:pk>/retrage/', invitatie_retragere, name='invitatie_retragere'),

    # ── Statistici invitație ─────────────────────────────────────────────────
    path('invitatie/<uuid:pk>/statistici/', invitatie_statistici, name='invitatie_statistici'),

    # ── Export invitație ──────────────────────────────────────────────────────
    path('invitatie/<uuid:pk>/export/jpg/', export_jpg, name='export_jpg'),
    path('invitatie/<uuid:pk>/export/pdf/', export_pdf, name='export_pdf'),

    # ── Invitație publică (link personalizat / UUID) ──────────────────────────
    path('inv/<str:slug_or_id>/', invitatie_publica_by_slug, name='inv_publica'),
    path('inv/<str:slug_or_id>/confirmare/', rsvp_confirmare, name='rsvp_confirmare'),
]
