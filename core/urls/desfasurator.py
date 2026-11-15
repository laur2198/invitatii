"""Rute: Desfășurător."""
from django.urls import path

from core.views.desfasurator import (
    timeline_export_pdf,
    timeline_moment_create,
    timeline_moment_edit,
    timeline_public,
    timeline_viewer,
)

urlpatterns = [
    # ── Timeline / Desfășurător (5.4) ─────────────────────────────────────────
    path('timeline/', timeline_viewer, name='timeline'),
    path('timeline/api/', timeline_moment_create, name='timeline_moment_create'),
    path('timeline/api/<int:moment_id>/', timeline_moment_edit, name='timeline_moment_edit'),
    path('timeline/pdf/', timeline_export_pdf, name='timeline_export_pdf'),
    path('inv/<str:slug_or_id>/timeline/', timeline_public, name='timeline_public'),
]
