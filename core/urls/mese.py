"""Rute: Planul de mese."""
from django.urls import path

from core import views

urlpatterns = [
    # ── Organizare mese ───────────────────────────────────────────────────────
    path('mese/', views.organizare_mese_viewer, name='organizare_mese'),
    path('mese/api/', views.organizare_mese_api, name='organizare_mese_api'),
    path('mese/pdf/', views.mese_export_pdf, name='mese_export_pdf'),
]
