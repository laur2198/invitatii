"""Rute: Notificări in-app."""
from django.urls import path

from core import views

urlpatterns = [
    # ── Notificări in-app ────────────────────────────────────────────────────
    path('notificari/', views.notificari_viewer, name='notificari'),
    path('notificari/api/', views.notificari_api, name='notificari_api'),
    path('notificari/<int:pk>/citit/', views.notificare_citita, name='notificare_citita'),
    path('notificari/toate-citite/', views.notificari_toate_citite, name='notificari_toate_citite'),
]
