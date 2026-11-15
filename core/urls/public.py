"""Rute: Pagini publice și blog."""
from django.urls import path

from core.views.public import (
    blog_articol_viewer,
    blog_viewer,
    contact_submit_api,
    contact_viewer,
    despre_viewer,
    galerie_landing,
    home_viewer,
    privacy_viewer,
    terms_viewer,
)

urlpatterns = [
    # ── Pagini publice ──────────────────────────────────────────────────────
    path('', home_viewer, name='home'),
    path('contact/', contact_viewer, name='contact'),
    path('contact/submit/', contact_submit_api, name='contact_submit'),
    path('termeni/', terms_viewer, name='terms'),
    path('confidentialitate/', privacy_viewer, name='privacy'),
    path('galerie-foto/', galerie_landing, name='galerie_landing'),
    path('despre/', despre_viewer, name='despre'),
    path('blog/', blog_viewer, name='blog'),
    path('blog/<slug:slug>/', blog_articol_viewer, name='blog_articol'),
]
