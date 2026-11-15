"""Rute: Admin intern."""
from django.urls import path

from core.views.admin_intern import saas_admin

urlpatterns = [
    # ── SaaS Admin intern ─────────────────────────────────────────────────────
    path('fioriuniti-admin/', saas_admin, name='saas_admin'),
]
