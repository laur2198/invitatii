"""Rute: Notificări in-app."""
from django.urls import path

from core.views.notificari import (
    notificare_citita,
    notificari_api,
    notificari_toate_citite,
    notificari_viewer,
)

urlpatterns = [
    # ── Notificări in-app ────────────────────────────────────────────────────
    path('notificari/', notificari_viewer, name='notificari'),
    path('notificari/api/', notificari_api, name='notificari_api'),
    path('notificari/<int:pk>/citit/', notificare_citita, name='notificare_citita'),
    path('notificari/toate-citite/', notificari_toate_citite, name='notificari_toate_citite'),
]
