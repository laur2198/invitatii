"""Rute: Prețuri și plăți Stripe."""
from django.urls import path

from core.views.plati import (
    preturi_viewer,
    stripe_cancel,
    stripe_create_checkout,
    stripe_success,
    stripe_webhook,
)

urlpatterns = [
    # ── Prețuri ───────────────────────────────────────────────────────────────
    path('preturi/', preturi_viewer, name='preturi'),

    # ── Stripe ────────────────────────────────────────────────────────────────
    path('stripe/checkout/', stripe_create_checkout, name='stripe_create_checkout'),
    path('stripe/success/', stripe_success, name='stripe_success'),
    path('stripe/cancel/', stripe_cancel, name='stripe_cancel'),
    path('stripe/webhook/', stripe_webhook, name='stripe_webhook'),
]
