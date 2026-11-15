"""Rute: Checklist."""
from django.urls import path

from core import views

urlpatterns = [
    # ── Checklist organizare (5.3) ────────────────────────────────────────────
    path('checklist/', views.checklist_viewer, name='checklist'),
    path('checklist/api/', views.checklist_task_create, name='checklist_task_create'),
    path('checklist/api/<int:task_id>/', views.checklist_task_edit, name='checklist_task_edit'),
    path('checklist/suggestii/', views.checklist_generate_suggestions, name='checklist_suggestions'),
    path('checklist/reorder/', views.checklist_reorder, name='checklist_reorder'),
]
