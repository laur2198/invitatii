"""Rute: Etichete (ascuns la lansare)."""
from django.urls import path

from core.features import rute_cu_flag
from core.views.etichete import etichete_pdf, etichete_preview

urlpatterns = [
    # Generator etichete (5.6)
    *rute_cu_flag("etichete", [
        path('etichete/', etichete_preview, name='etichete_preview'),
        path('etichete/pdf/', etichete_pdf, name='etichete_pdf'),
    ]),
]
