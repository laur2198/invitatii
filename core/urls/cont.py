"""Rute: Contul utilizatorului."""
from django.urls import path

from core.views.cont import (
    cont_export_date,
    cont_retrimite_verificare,
    cont_setari,
    cont_sterge,
)
from core.views.plati import factura_download, plati_retrimite_bon, plati_viewer

urlpatterns = [
    # ── Setări cont ───────────────────────────────────────────────────────────
    path('cont/setari/', cont_setari, name='cont_setari'),
    path('cont/verificare-email/', cont_retrimite_verificare, name='cont_retrimite_verificare'),
    path('cont/sterge/', cont_sterge, name='cont_sterge'),
    path('cont/export-date/', cont_export_date, name='cont_export_date'),
    path('cont/plati/', plati_viewer, name='plati'),
    path('cont/plati/<int:purchase_id>/factura/', factura_download, name='factura_download'),
    path('cont/plati/<int:purchase_id>/retrimite-bon/', plati_retrimite_bon, name='plati_retrimite_bon'),
]
