"""Rute: Admin intern."""
from django.urls import path

from core import views

urlpatterns = [
    # ── SaaS Admin intern ─────────────────────────────────────────────────────
    path('fioriuniti-admin/', views.saas_admin, name='saas_admin'),
]
