"""Rute: Dashboard."""
from django.urls import path

from core import views

urlpatterns = [
    # ── Dashboard ────────────────────────────────────────────────────────────
    path('dashboard/', views.dashboard_viewer, name='dashboard'),
    path('dashboard/set-inv/', views.set_active_invitation, name='set_active_invitation'),
]
