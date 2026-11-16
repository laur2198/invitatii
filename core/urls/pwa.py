"""Rute: PWA (service worker la rădăcină)."""
from django.urls import path

from core.views.pwa import service_worker

urlpatterns = [
    path('sw.js', service_worker, name='service_worker'),
]
