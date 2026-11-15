"""Rute: Statistici extinse (ascuns la lansare)."""
from django.urls import path

from core import views
from core.features import rute_cu_flag

urlpatterns = [
    # Statistici complete (8.1)
    *rute_cu_flag("statistici_extinse", [
        path('stats/', views.stats_dashboard, name='stats_dashboard'),
    ]),
]
