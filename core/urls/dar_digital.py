"""Rute: Dar digital (ascuns la lansare)."""
from django.urls import path

from core.features import rute_cu_flag
from core.views.dar_digital import (
    dar_digital_config_api,
    dar_digital_create_intent,
    dar_digital_dashboard,
    dar_digital_public,
    dar_digital_webhook,
)

urlpatterns = [
    # ── Dar digital (7.4) ────────────────────────────────────────────────────
    *rute_cu_flag("dar_digital", [
        path('dar-digital/', dar_digital_dashboard, name='dar_digital_dashboard'),
        path('dar-digital/config/', dar_digital_config_api, name='dar_digital_config'),
        path('dar-digital/webhook/', dar_digital_webhook, name='dar_digital_webhook'),
        path('inv/<str:slug_or_id>/dar/', dar_digital_public, name='dar_digital_public'),
        path('inv/<str:slug_or_id>/dar/intent/', dar_digital_create_intent, name='dar_digital_intent'),
    ]),
]
