"""Rute: Onboarding-ul contului nou."""
from django.urls import path

from core.views.onboarding import onboarding_viewer

urlpatterns = [
    path('cont/onboarding/', onboarding_viewer, name='onboarding'),
]
