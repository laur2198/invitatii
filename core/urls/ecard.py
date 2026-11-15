"""Rute: eCard (ascuns la lansare)."""
from django.urls import path

from core.features import rute_cu_flag
from core.views.ecard import ecard_broadcast_api, ecard_editor, ecard_public, ecard_save_api

urlpatterns = [
    # ── eCard mulțumire (7.3) ─────────────────────────────────────────────────
    *rute_cu_flag("ecard", [
        path('ecard/', ecard_editor, name='ecard_editor'),
        path('ecard/api/', ecard_save_api, name='ecard_save'),
        path('ecard/broadcast/', ecard_broadcast_api, name='ecard_broadcast'),
        path('inv/<str:slug_or_id>/ecard/', ecard_public, name='ecard_public'),
    ]),
]
