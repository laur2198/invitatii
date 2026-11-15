"""Rute: Prețuri și plăți Stripe."""
from django.urls import path

from core import views

urlpatterns = [
    # ── Prețuri ───────────────────────────────────────────────────────────────
    path('preturi/', views.preturi_viewer, name='preturi'),

    # ── Stripe ────────────────────────────────────────────────────────────────
    path('stripe/checkout/', views.stripe_create_checkout, name='stripe_create_checkout'),
    path('stripe/success/', views.stripe_success, name='stripe_success'),
    path('stripe/cancel/', views.stripe_cancel, name='stripe_cancel'),
    path('stripe/webhook/', views.stripe_webhook, name='stripe_webhook'),
]
