"""Rute: Galeria foto/video (organizator + invitați)."""
from django.urls import path

from core import views

urlpatterns = [
    # ── Galerie (zona autentificată) ──────────────────────────────────────────
    path('galerie/', views.galerie_foto_viewer, name='galerie_foto'),

    # ── Galerie publică (invitați) ────────────────────────────────────────────
    path('galerie-publica/<str:slug_or_id>/', views.galerie_publica_viewer, name='galerie_publica'),
    path('galerie-publica/<str:slug_or_id>/mesaj/', views.galerie_publica_message_api, name='galerie_publica_message_api'),
    path('galerie-publica/<str:slug_or_id>/acces/', views.galerie_publica_access_api, name='galerie_publica_access_api'),
    path('galerie-publica/<str:slug_or_id>/media/', views.galerie_publica_media_api, name='galerie_publica_media_api'),
    path('galerie-publica/<str:slug_or_id>/upload/', views.galerie_publica_upload_api, name='galerie_publica_upload_api'),
    path('galerie-publica/<str:slug_or_id>/upload-guest/', views.galerie_publica_guest_upload_api, name='galerie_publica_guest_upload'),
    path('galerie-publica/<str:slug_or_id>/modereaza/', views.galerie_moderare_api, name='galerie_moderare'),
    path('galerie-publica/<str:slug_or_id>/auto-aprobare/', views.galerie_auto_approve_api, name='galerie_auto_aprobare'),
    path('galerie-publica/<str:slug_or_id>/pending/', views.galerie_pending_api, name='galerie_pending'),
    path('galerie-publica/<str:slug_or_id>/cerere-stergere/', views.galerie_cerere_stergere_api, name='galerie_cerere_stergere'),
    path('galerie-publica/<str:slug_or_id>/cerere-stergere/<int:cerere_pk>/', views.galerie_cerere_stergere_procesa_api, name='galerie_cerere_stergere_procesa'),
    path('galerie-publica/<str:slug_or_id>/cereri/', views.galerie_cereri_stergere_list_api, name='galerie_cereri_list'),
    path('galerie-publica/<str:slug_or_id>/guestbook/', views.galerie_guestbook_api, name='galerie_guestbook'),
    path('galerie-publica/<str:slug_or_id>/guestbook/<int:mesaj_pk>/', views.galerie_guestbook_modereaza_api, name='galerie_guestbook_modereaza'),

    # ── Galerie autentificată — QR, Statistici, ZIP, Print ───────────────────
    path('galerie/<uuid:pk>/qr/', views.galerie_qr_view, name='galerie_qr'),
    path('galerie/<uuid:pk>/statistici/', views.galerie_statistici_view, name='galerie_statistici'),
    path('galerie/<uuid:pk>/download-zip/', views.galerie_download_zip_owner, name='galerie_download_zip'),
    path('galerie/<uuid:pk>/guestbook/print/', views.galerie_guestbook_print, name='galerie_guestbook_print'),
    path('galerie-publica/<str:slug_or_id>/download-zip/', views.galerie_download_zip_guest, name='galerie_download_zip_guest'),
]
