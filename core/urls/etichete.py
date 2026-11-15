"""Rute: Etichete (ascuns la lansare)."""
from django.urls import path

from core import views
from core.features import rute_cu_flag

urlpatterns = [
    # Generator etichete (5.6)
    *rute_cu_flag("etichete", [
        path('etichete/', views.etichete_preview, name='etichete_preview'),
        path('etichete/pdf/', views.etichete_pdf, name='etichete_pdf'),
    ]),
]
