"""Rute: Dashboard."""
from django.urls import path

from core.views.dashboard import dashboard_viewer, set_active_invitation

urlpatterns = [
    # ── Dashboard ────────────────────────────────────────────────────────────
    path('dashboard/', dashboard_viewer, name='dashboard'),
    path('dashboard/set-inv/', set_active_invitation, name='set_active_invitation'),
]
