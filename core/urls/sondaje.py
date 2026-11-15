"""Rute: Sondaje (ascuns la lansare)."""
from django.urls import path

from core.features import rute_cu_flag
from core.views.sondaje import (
    sondaj_create,
    sondaj_edit,
    sondaj_public_api,
    sondaj_raspunde_api,
    sondaje_dashboard,
    sondaje_export_csv,
    sondaje_export_pdf,
)

urlpatterns = [
    # ── Sondaje (7.2) ─────────────────────────────────────────────────────────
    *rute_cu_flag("sondaje", [
        path('sondaje/', sondaje_dashboard, name='sondaje_dashboard'),
        path('sondaje/api/', sondaj_create, name='sondaj_create'),
        path('sondaje/api/<int:sondaj_id>/', sondaj_edit, name='sondaj_edit'),
        path('sondaje/export/csv/', sondaje_export_csv, name='sondaje_export_csv'),
        path('sondaje/export/pdf/', sondaje_export_pdf, name='sondaje_export_pdf'),
        path('inv/<str:slug_or_id>/sondaje/', sondaj_public_api, name='sondaj_public'),
        path('inv/<str:slug_or_id>/sondaje/<int:sondaj_id>/raspunde/', sondaj_raspunde_api, name='sondaj_raspunde'),
    ]),
]
