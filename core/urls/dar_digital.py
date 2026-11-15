"""Rute: Dar digital (ascuns la lansare)."""
from django.urls import path

from core import views
from core.features import rute_cu_flag

urlpatterns = [
    # ── Dar digital (7.4) ────────────────────────────────────────────────────
    *rute_cu_flag("dar_digital", [
        path('dar-digital/', views.dar_digital_dashboard, name='dar_digital_dashboard'),
        path('dar-digital/config/', views.dar_digital_config_api, name='dar_digital_config'),
        path('dar-digital/webhook/', views.dar_digital_webhook, name='dar_digital_webhook'),
        path('inv/<str:slug_or_id>/dar/', views.dar_digital_public, name='dar_digital_public'),
        path('inv/<str:slug_or_id>/dar/intent/', views.dar_digital_create_intent, name='dar_digital_intent'),
    ]),
]
