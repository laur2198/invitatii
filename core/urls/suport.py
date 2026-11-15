"""Rute: Suport / knowledge base."""
from django.urls import path

from core import views

urlpatterns = [
    # ── Suport / Knowledge base ───────────────────────────────────────────────
    path('suport/', views.suport_viewer, name='suport'),
    path('suport/<slug:slug>/', views.suport_articol, name='suport_articol'),
    path('suport/<slug:slug>/rating/', views.suport_articol_rating, name='suport_articol_rating'),
]
