"""Rute: Invitația: catalog, editor, hub, pagina publică, statistici, export."""
from django.urls import path

from core import views

urlpatterns = [
    # ── Catalog / Șabloane ──────────────────────────────────────────────────
    path('catalog/', views.catalog_viewer, name='catalog'),
    path('catalog/model/<str:model>/', views.afisare_model, name='afisare_model'),
    path('catalog/aplica/<str:sablon>/', views.sablon_viewer, name='sablon'),

    # ── Invitații (CRUD) ─────────────────────────────────────────────────────
    path('invitatie/creare/', views.InvitatieCreateView.as_view(), name='creare_invitatie'),
    path('invitatie/editare/', views.CreateViewInfo.as_view(), name='edit'),
    path('invitatie/autosave/', views.invitatie_autosave, name='invitatie_autosave'),
    path('invitatie/sterge/<uuid:pk>/', views.InvitatieDeleteView.as_view(), name='sterge_invitatie'),
    path('invitatie/lista/', views.invitatiile_mele, name='invitatiile_mele'),
    path('invitatie/<uuid:pk>/hub/', views.invitatie_hub, name='invitatie_hub'),

    # ── Statistici invitație ─────────────────────────────────────────────────
    path('invitatie/<uuid:pk>/statistici/', views.invitatie_statistici, name='invitatie_statistici'),

    # ── Export invitație ──────────────────────────────────────────────────────
    path('invitatie/<uuid:pk>/export/jpg/', views.export_jpg, name='export_jpg'),
    path('invitatie/<uuid:pk>/export/pdf/', views.export_pdf, name='export_pdf'),

    # ── Invitație publică (link personalizat / UUID) ──────────────────────────
    path('inv/<str:slug_or_id>/', views.invitatie_publica_by_slug, name='inv_publica'),
    path('inv/<str:slug_or_id>/confirmare/', views.rsvp_confirmare, name='rsvp_confirmare'),
]
