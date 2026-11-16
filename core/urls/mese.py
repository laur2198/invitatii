"""Rute: Planul de mese."""
from django.urls import path

from core.views.mese.export import mese_export_pdf
from core.views.mese.pagina import organizare_mese_api, organizare_mese_viewer

urlpatterns = [
    # ── Organizare mese ───────────────────────────────────────────────────────
    path('mese/', organizare_mese_viewer, name='organizare_mese'),
    path('mese/api/', organizare_mese_api, name='organizare_mese_api'),
    path('mese/pdf/', mese_export_pdf, name='mese_export_pdf'),
]
