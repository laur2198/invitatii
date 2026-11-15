"""Rute: Colaboratori."""
from django.urls import path

from core import views

urlpatterns = [
    # ── Colaboratori ──────────────────────────────────────────────────────────
    path('colaboratori/', views.colaboratori_viewer, name='colaboratori'),
    path('colaboratori/invita/', views.colaborator_invita, name='colaborator_invita'),
    path('colaboratori/activitate/', views.activitate_log, name='activitate_log'),
    path('colaboratori/<int:collab_id>/rol/', views.colaborator_schimba_rol, name='colaborator_schimba_rol'),
    path('colaboratori/<int:collab_id>/sterge/', views.colaborator_sterge, name='colaborator_sterge'),
    path('colaboratori/accepta/<str:token>/', views.colaborator_accepta, name='colaborator_accepta'),
    path('colaboratori/<int:collab_id>/perms/', views.colaborator_perms_api, name='colaborator_perms'),
]
