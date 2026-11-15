"""Rute: eCard (ascuns la lansare)."""
from django.urls import path

from core import views
from core.features import rute_cu_flag

urlpatterns = [
    # ── eCard mulțumire (7.3) ─────────────────────────────────────────────────
    *rute_cu_flag("ecard", [
        path('ecard/', views.ecard_editor, name='ecard_editor'),
        path('ecard/api/', views.ecard_save_api, name='ecard_save'),
        path('ecard/broadcast/', views.ecard_broadcast_api, name='ecard_broadcast'),
        path('inv/<str:slug_or_id>/ecard/', views.ecard_public, name='ecard_public'),
    ]),
]
