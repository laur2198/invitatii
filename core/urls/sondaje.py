"""Rute: Sondaje (ascuns la lansare)."""
from django.urls import path

from core import views
from core.features import rute_cu_flag

urlpatterns = [
    # ── Sondaje (7.2) ─────────────────────────────────────────────────────────
    *rute_cu_flag("sondaje", [
        path('sondaje/', views.sondaje_dashboard, name='sondaje_dashboard'),
        path('sondaje/api/', views.sondaj_create, name='sondaj_create'),
        path('sondaje/api/<int:sondaj_id>/', views.sondaj_edit, name='sondaj_edit'),
        path('sondaje/export/csv/', views.sondaje_export_csv, name='sondaje_export_csv'),
        path('sondaje/export/pdf/', views.sondaje_export_pdf, name='sondaje_export_pdf'),
        path('inv/<str:slug_or_id>/sondaje/', views.sondaj_public_api, name='sondaj_public'),
        path('inv/<str:slug_or_id>/sondaje/<int:sondaj_id>/raspunde/', views.sondaj_raspunde_api, name='sondaj_raspunde'),
    ]),
]
