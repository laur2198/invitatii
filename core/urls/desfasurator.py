"""Rute: Desfășurător."""
from django.urls import path

from core import views

urlpatterns = [
    # ── Timeline / Desfășurător (5.4) ─────────────────────────────────────────
    path('timeline/', views.timeline_viewer, name='timeline'),
    path('timeline/api/', views.timeline_moment_create, name='timeline_moment_create'),
    path('timeline/api/<int:moment_id>/', views.timeline_moment_edit, name='timeline_moment_edit'),
    path('timeline/pdf/', views.timeline_export_pdf, name='timeline_export_pdf'),
    path('inv/<str:slug_or_id>/timeline/', views.timeline_public, name='timeline_public'),
]
