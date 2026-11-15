"""Rute: Colaboratori."""
from django.urls import path

from core.views.colaboratori.activitate import activitate_log
from core.views.colaboratori.gestionare import (
    colaborator_accepta,
    colaborator_invita,
    colaborator_perms_api,
    colaborator_schimba_rol,
    colaborator_sterge,
    colaboratori_viewer,
)

urlpatterns = [
    # ── Colaboratori ──────────────────────────────────────────────────────────
    path('colaboratori/', colaboratori_viewer, name='colaboratori'),
    path('colaboratori/invita/', colaborator_invita, name='colaborator_invita'),
    path('colaboratori/activitate/', activitate_log, name='activitate_log'),
    path('colaboratori/<int:collab_id>/rol/', colaborator_schimba_rol, name='colaborator_schimba_rol'),
    path('colaboratori/<int:collab_id>/sterge/', colaborator_sterge, name='colaborator_sterge'),
    path('colaboratori/accepta/<str:token>/', colaborator_accepta, name='colaborator_accepta'),
    path('colaboratori/<int:collab_id>/perms/', colaborator_perms_api, name='colaborator_perms'),
]
