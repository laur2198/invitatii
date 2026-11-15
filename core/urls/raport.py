"""Rute: Raport post-eveniment."""
from django.urls import path

from core.views.raport import raport_eveniment

urlpatterns = [
    # Raport post-eveniment (8.2)
    path('raport/', raport_eveniment, name='raport_eveniment'),
]
