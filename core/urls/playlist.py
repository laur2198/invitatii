"""Rute: Playlist DJ (ascuns la lansare)."""
from django.urls import path

from core.features import rute_cu_flag
from core.views.playlist import (
    playlist_dashboard,
    playlist_export_csv,
    playlist_export_pdf,
    playlist_public_api,
    playlist_sterge_api,
    playlist_sugestie_api,
    playlist_vot_api,
)

urlpatterns = [
    # ── DJ Playlist (7.1) — dashboard + public ────────────────────────────────
    *rute_cu_flag("playlist", [
        path('playlist/', playlist_dashboard, name='playlist_dashboard'),
        path('playlist/<int:melodie_id>/sterge/', playlist_sterge_api, name='playlist_sterge'),
        path('playlist/export/csv/', playlist_export_csv, name='playlist_export_csv'),
        path('playlist/export/pdf/', playlist_export_pdf, name='playlist_export_pdf'),
        path('inv/<str:slug_or_id>/playlist/', playlist_public_api, name='playlist_public'),
        path('inv/<str:slug_or_id>/playlist/sugestie/', playlist_sugestie_api, name='playlist_sugestie'),
        path('inv/<str:slug_or_id>/playlist/<int:melodie_id>/vot/', playlist_vot_api, name='playlist_vot'),
    ]),
]
