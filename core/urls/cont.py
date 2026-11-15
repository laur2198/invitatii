"""Rute: Contul utilizatorului."""
from django.urls import path

from core import views

urlpatterns = [
    # ── Setări cont ───────────────────────────────────────────────────────────
    path('cont/onboarding/gata/', views.onboarding_done, name='onboarding_done'),
    path('cont/setari/', views.cont_setari, name='cont_setari'),
    path('cont/sterge/', views.cont_sterge, name='cont_sterge'),
    path('cont/export-date/', views.cont_export_date, name='cont_export_date'),
    path('cont/plati/', views.plati_viewer, name='plati'),
    path('cont/plati/<int:purchase_id>/factura/', views.factura_download, name='factura_download'),
    path('cont/plati/<int:purchase_id>/retrimite-bon/', views.plati_retrimite_bon, name='plati_retrimite_bon'),
]
