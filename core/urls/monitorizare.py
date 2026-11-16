"""Rute: monitorizare (rapoarte CSP, healthz)."""
from django.urls import path

from core.views.monitorizare import csp_raport, healthz

urlpatterns = [
    path('csp-report/', csp_raport, name='csp_raport'),
    path('healthz/', healthz, name='healthz'),
]
