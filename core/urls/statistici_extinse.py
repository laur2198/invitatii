"""Rute: Statistici extinse (ascuns la lansare)."""
from django.urls import path

from core.features import rute_cu_flag
from core.views.statistici.extinse import stats_dashboard

urlpatterns = [
    # Statistici complete (8.1)
    *rute_cu_flag("statistici_extinse", [
        path('stats/', stats_dashboard, name='stats_dashboard'),
    ]),
]
