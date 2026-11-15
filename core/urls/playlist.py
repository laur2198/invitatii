"""Rute: Playlist DJ (ascuns la lansare)."""
from django.urls import path

from core import views
from core.features import rute_cu_flag

urlpatterns = [
    # ── DJ Playlist (7.1) — dashboard + public ────────────────────────────────
    *rute_cu_flag("playlist", [
        path('playlist/', views.playlist_dashboard, name='playlist_dashboard'),
        path('playlist/<int:melodie_id>/sterge/', views.playlist_sterge_api, name='playlist_sterge'),
        path('playlist/export/csv/', views.playlist_export_csv, name='playlist_export_csv'),
        path('playlist/export/pdf/', views.playlist_export_pdf, name='playlist_export_pdf'),
        path('inv/<str:slug_or_id>/playlist/', views.playlist_public_api, name='playlist_public'),
        path('inv/<str:slug_or_id>/playlist/sugestie/', views.playlist_sugestie_api, name='playlist_sugestie'),
        path('inv/<str:slug_or_id>/playlist/<int:melodie_id>/vot/', views.playlist_vot_api, name='playlist_vot'),
    ]),
]
