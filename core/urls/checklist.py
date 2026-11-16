"""Rute: Checklist."""
from django.urls import path

from core.views.checklist import (
    checklist_generate_suggestions,
    checklist_reorder,
    checklist_task_create,
    checklist_task_edit,
    checklist_viewer,
)

urlpatterns = [
    # ── Checklist organizare (5.3) ────────────────────────────────────────────
    path('checklist/', checklist_viewer, name='checklist'),
    path('checklist/api/', checklist_task_create, name='checklist_task_create'),
    path('checklist/api/<int:task_id>/', checklist_task_edit, name='checklist_task_edit'),
    path('checklist/suggestii/', checklist_generate_suggestions, name='checklist_suggestions'),
    path('checklist/reorder/', checklist_reorder, name='checklist_reorder'),
]
