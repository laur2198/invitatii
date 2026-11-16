"""Rute: Suport / knowledge base."""
from django.urls import path

from core.views.suport import suport_articol, suport_articol_rating, suport_viewer

urlpatterns = [
    # ── Suport / Knowledge base ───────────────────────────────────────────────
    path('suport/', suport_viewer, name='suport'),
    path('suport/<slug:slug>/', suport_articol, name='suport_articol'),
    path('suport/<slug:slug>/rating/', suport_articol_rating, name='suport_articol_rating'),
]
