"""Rute: Raport post-eveniment."""
from django.urls import path

from core import views

urlpatterns = [
    # Raport post-eveniment (8.2)
    path('raport/', views.raport_eveniment, name='raport_eveniment'),
]
