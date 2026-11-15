"""Rute: Pagini publice și blog."""
from django.urls import path

from core import views

urlpatterns = [
    # ── Pagini publice ──────────────────────────────────────────────────────
    path('', views.home_viewer, name='home'),
    path('contact/', views.contact_viewer, name='contact'),
    path('contact/submit/', views.contact_submit_api, name='contact_submit'),
    path('termeni/', views.terms_viewer, name='terms'),
    path('confidentialitate/', views.privacy_viewer, name='privacy'),
    path('galerie-foto/', views.galerie_landing, name='galerie_landing'),
    path('despre/', views.despre_viewer, name='despre'),
    path('blog/', views.blog_viewer, name='blog'),
    path('blog/<slug:slug>/', views.blog_articol_viewer, name='blog_articol'),
]
