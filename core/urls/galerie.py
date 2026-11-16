"""Rute: Galeria foto/video (organizator + invitați)."""
from django.urls import path

from core.views.galerie.cod import galerie_cod_regenereaza, galerie_incarcari_comuta
from core.views.galerie.export import galerie_download_zip_guest, galerie_download_zip_owner
from core.views.galerie.guestbook import (
    galerie_guestbook_api,
    galerie_guestbook_modereaza_api,
    galerie_guestbook_print,
)
from core.views.galerie.intrare_qr import galerie_publica_intra_api
from core.views.galerie.moderare import (
    galerie_auto_approve_api,
    galerie_cerere_stergere_api,
    galerie_cerere_stergere_procesa_api,
    galerie_cereri_stergere_list_api,
    galerie_moderare_api,
    galerie_pending_api,
)
from core.views.galerie.organizator import (
    galerie_foto_viewer,
    galerie_qr_view,
    galerie_statistici_view,
)
from core.views.galerie.public import (
    galerie_publica_access_api,
    galerie_publica_media_api,
    galerie_publica_message_api,
    galerie_publica_viewer,
)
from core.views.galerie.upload import galerie_publica_guest_upload_api, galerie_publica_upload_api
from core.views.galerie.upload_direct import (
    galerie_upload_direct_anuleaza_api,
    galerie_upload_direct_confirma_api,
    galerie_upload_direct_init_api,
)

urlpatterns = [
    # ── Galerie (zona autentificată) ──────────────────────────────────────────
    path('galerie/', galerie_foto_viewer, name='galerie_foto'),

    # ── Galerie publică (invitați) ────────────────────────────────────────────
    path('galerie-publica/<str:slug_or_id>/', galerie_publica_viewer, name='galerie_publica'),
    path('galerie-publica/<str:slug_or_id>/mesaj/', galerie_publica_message_api, name='galerie_publica_message_api'),
    path('galerie-publica/<str:slug_or_id>/acces/', galerie_publica_access_api, name='galerie_publica_access_api'),
    path('galerie-publica/<str:slug_or_id>/intra/', galerie_publica_intra_api, name='galerie_publica_intra'),
    path('galerie-publica/<str:slug_or_id>/media/', galerie_publica_media_api, name='galerie_publica_media_api'),
    path('galerie-publica/<str:slug_or_id>/upload/', galerie_publica_upload_api, name='galerie_publica_upload_api'),
    path('galerie-publica/<str:slug_or_id>/upload-guest/', galerie_publica_guest_upload_api,
         name='galerie_publica_guest_upload'),
    # Upload direct în R2 (S8): inițiere → PUT din browser → confirmare
    path('galerie-publica/<str:slug_or_id>/upload-direct/', galerie_upload_direct_init_api,
         name='galerie_upload_direct_init'),
    path('galerie-publica/<str:slug_or_id>/upload-direct/confirma/', galerie_upload_direct_confirma_api,
         name='galerie_upload_direct_confirma'),
    path('galerie-publica/<str:slug_or_id>/upload-direct/anuleaza/', galerie_upload_direct_anuleaza_api,
         name='galerie_upload_direct_anuleaza'),
    path('galerie-publica/<str:slug_or_id>/modereaza/', galerie_moderare_api, name='galerie_moderare'),
    path('galerie-publica/<str:slug_or_id>/auto-aprobare/', galerie_auto_approve_api, name='galerie_auto_aprobare'),
    path('galerie-publica/<str:slug_or_id>/pending/', galerie_pending_api, name='galerie_pending'),
    path('galerie-publica/<str:slug_or_id>/cerere-stergere/', galerie_cerere_stergere_api,
         name='galerie_cerere_stergere'),
    path('galerie-publica/<str:slug_or_id>/cerere-stergere/<int:cerere_pk>/', galerie_cerere_stergere_procesa_api,
         name='galerie_cerere_stergere_procesa'),
    path('galerie-publica/<str:slug_or_id>/cereri/', galerie_cereri_stergere_list_api, name='galerie_cereri_list'),
    path('galerie-publica/<str:slug_or_id>/guestbook/', galerie_guestbook_api, name='galerie_guestbook'),
    path('galerie-publica/<str:slug_or_id>/guestbook/<int:mesaj_pk>/', galerie_guestbook_modereaza_api,
         name='galerie_guestbook_modereaza'),

    # ── Galerie autentificată — QR, Statistici, ZIP, Print ───────────────────
    path('galerie/<uuid:pk>/qr/', galerie_qr_view, name='galerie_qr'),
    path('galerie/<uuid:pk>/cod/regenereaza/', galerie_cod_regenereaza, name='galerie_cod_regenereaza'),
    path('galerie/<uuid:pk>/incarcari/', galerie_incarcari_comuta, name='galerie_incarcari'),
    path('galerie/<uuid:pk>/statistici/', galerie_statistici_view, name='galerie_statistici'),
    path('galerie/<uuid:pk>/download-zip/', galerie_download_zip_owner, name='galerie_download_zip'),
    path('galerie/<uuid:pk>/guestbook/print/', galerie_guestbook_print, name='galerie_guestbook_print'),
    path('galerie-publica/<str:slug_or_id>/download-zip/', galerie_download_zip_guest,
         name='galerie_download_zip_guest'),
]
