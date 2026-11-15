from django.urls import path, include
from django.contrib.auth.views import (
    LogoutView,
    PasswordResetView,
    PasswordResetDoneView,
    PasswordResetConfirmView,
    PasswordResetCompleteView,
)
from . import views
from .features import rute_cu_flag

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

    # ── Autentificare ────────────────────────────────────────────────────────
    path('login/', views.login_viewer, name='login'),
    path('register/', views.register_viewer, name='register'),
    path('logout/', LogoutView.as_view(next_page='home'), name='logout'),

    # ── Resetare parolă ──────────────────────────────────────────────────────
    path('parola/resetare/', PasswordResetView.as_view(
        template_name='auth/password_reset.html',
        email_template_name='auth/password_reset_email.txt',
        subject_template_name='auth/password_reset_subject.txt',
        success_url='/parola/resetare/trimis/',
    ), name='password_reset'),
    path('parola/resetare/trimis/', PasswordResetDoneView.as_view(
        template_name='auth/password_reset_done.html',
    ), name='password_reset_done'),
    path('parola/resetare/<uidb64>/<token>/', PasswordResetConfirmView.as_view(
        template_name='auth/password_reset_confirm.html',
        success_url='/parola/resetare/gata/',
    ), name='password_reset_confirm'),
    path('parola/resetare/gata/', PasswordResetCompleteView.as_view(
        template_name='auth/password_reset_complete.html',
    ), name='password_reset_complete'),

    # ── Autentificare socială (Google, Facebook) ─────────────────────────────
    path('social/', include('allauth.urls')),

    # ── Catalog / Șabloane ──────────────────────────────────────────────────
    path('catalog/', views.catalog_viewer, name='catalog'),
    path('catalog/model/<str:model>/', views.afisare_model, name='afisare_model'),
    path('catalog/aplica/<str:sablon>/', views.sablon_viewer, name='sablon'),

    # ── Dashboard ────────────────────────────────────────────────────────────
    path('dashboard/', views.dashboard_viewer, name='dashboard'),
    path('dashboard/set-inv/', views.set_active_invitation, name='set_active_invitation'),

    # ── Notificări in-app ────────────────────────────────────────────────────
    path('notificari/', views.notificari_viewer, name='notificari'),
    path('notificari/api/', views.notificari_api, name='notificari_api'),
    path('notificari/<int:pk>/citit/', views.notificare_citita, name='notificare_citita'),
    path('notificari/toate-citite/', views.notificari_toate_citite, name='notificari_toate_citite'),

    # ── Invitații (CRUD) ─────────────────────────────────────────────────────
    path('invitatie/creare/', views.InvitatieCreateView.as_view(), name='creare_invitatie'),
    path('invitatie/editare/', views.CreateViewInfo.as_view(), name='edit'),
    path('invitatie/autosave/', views.invitatie_autosave, name='invitatie_autosave'),
    path('invitatie/sterge/<uuid:pk>/', views.InvitatieDeleteView.as_view(), name='sterge_invitatie'),
    path('invitatie/lista/', views.invitatiile_mele, name='invitatiile_mele'),
    path('invitatie/<uuid:pk>/hub/', views.invitatie_hub, name='invitatie_hub'),

    # ── RSVP / Răspunsuri ────────────────────────────────────────────────────
    path('raspunsuri/', views.raspunsurile_mele, name='raspunsurile_mele'),

    # ── Galerie (zona autentificată) ──────────────────────────────────────────
    path('galerie/', views.galerie_foto_viewer, name='galerie_foto'),

    # ── Organizare mese ───────────────────────────────────────────────────────
    path('mese/', views.organizare_mese_viewer, name='organizare_mese'),
    path('mese/api/', views.organizare_mese_api, name='organizare_mese_api'),
    path('mese/pdf/', views.mese_export_pdf, name='mese_export_pdf'),

    # ── Budget ────────────────────────────────────────────────────────────────
    path('buget/', views.budget_summary, name='budget_summary'),
    path('buget/export/', views.budget_export_summary, name='budget_export_summary'),
    path('buget/export/pdf/', views.budget_export_pdf, name='budget_export_pdf'),
    path('buget/categorie/noua/', views.budget_category_create, name='budget_category_create'),
    path('buget/categorie/<int:category_id>/', views.budget_category_detail, name='budget_category_detail'),
    path('buget/categorie/<int:category_id>/editare/', views.budget_category_edit, name='budget_category_edit'),
    path('buget/categorie/<int:category_id>/sterge/', views.budget_category_delete, name='budget_category_delete'),
    path('buget/categorie/<int:category_id>/sus/', views.budget_category_move_up, name='budget_category_move_up'),
    path('buget/categorie/<int:category_id>/jos/', views.budget_category_move_down, name='budget_category_move_down'),
    path('buget/categorie/<int:category_id>/export/', views.budget_export_category, name='budget_export_category'),
    path('buget/item/nou/<int:category_id>/', views.budget_item_create, name='budget_item_create'),
    path('buget/item/<int:item_id>/editare/', views.budget_item_edit, name='budget_item_edit'),
    path('buget/item/<int:item_id>/sterge/', views.budget_item_delete, name='budget_item_delete'),

    # ── Statistici invitație ─────────────────────────────────────────────────
    path('invitatie/<uuid:pk>/statistici/', views.invitatie_statistici, name='invitatie_statistici'),

    # ── Export invitație ──────────────────────────────────────────────────────
    path('invitatie/<uuid:pk>/export/jpg/', views.export_jpg, name='export_jpg'),
    path('invitatie/<uuid:pk>/export/pdf/', views.export_pdf, name='export_pdf'),

    # ── Răspunsuri RSVP — acțiuni ────────────────────────────────────────────
    path('raspunsuri/<int:pk>/sterge/', views.delete_raspuns, name='delete_raspuns'),
    path('raspunsuri/<int:pk>/editeaza/', views.edit_raspuns, name='edit_raspuns'),
    path('raspunsuri/<int:pk>/prezent/', views.toggle_present, name='toggle_present'),
    path('raspunsuri/<int:raspuns_pk>/grup/<int:grup_pk>/', views.raspuns_toggle_grup, name='raspuns_toggle_grup'),

    # ── Grupuri & Etichete ────────────────────────────────────────────────────
    path('grupuri/', views.grupuri_dashboard, name='grupuri_dashboard'),
    path('grupuri/<int:pk>/', views.grup_detail, name='grup_detail'),

    # ── WhatsApp Generator ────────────────────────────────────────────────────
    path('whatsapp/', views.whatsapp_generator, name='whatsapp_generator'),

    # ── Invitație publică (link personalizat / UUID) ──────────────────────────
    path('inv/<str:slug_or_id>/', views.invitatie_publica_by_slug, name='inv_publica'),
    path('inv/<str:slug_or_id>/confirmare/', views.rsvp_confirmare, name='rsvp_confirmare'),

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

    # ── Colaboratori ──────────────────────────────────────────────────────────
    path('colaboratori/', views.colaboratori_viewer, name='colaboratori'),
    path('colaboratori/invita/', views.colaborator_invita, name='colaborator_invita'),
    path('colaboratori/activitate/', views.activitate_log, name='activitate_log'),
    path('colaboratori/<int:collab_id>/rol/', views.colaborator_schimba_rol, name='colaborator_schimba_rol'),
    path('colaboratori/<int:collab_id>/sterge/', views.colaborator_sterge, name='colaborator_sterge'),
    path('colaboratori/accepta/<str:token>/', views.colaborator_accepta, name='colaborator_accepta'),
    path('colaboratori/<int:collab_id>/perms/', views.colaborator_perms_api, name='colaborator_perms'),

    # ── Setări cont ───────────────────────────────────────────────────────────
    path('cont/onboarding/gata/', views.onboarding_done, name='onboarding_done'),
    path('cont/setari/', views.cont_setari, name='cont_setari'),
    path('cont/sterge/', views.cont_sterge, name='cont_sterge'),
    path('cont/export-date/', views.cont_export_date, name='cont_export_date'),
    path('cont/plati/', views.plati_viewer, name='plati'),
    path('cont/plati/<int:purchase_id>/factura/', views.factura_download, name='factura_download'),
    path('cont/plati/<int:purchase_id>/retrimite-bon/', views.plati_retrimite_bon, name='plati_retrimite_bon'),

    # ── Prețuri ───────────────────────────────────────────────────────────────
    path('preturi/', views.preturi_viewer, name='preturi'),

    # ── Stripe ────────────────────────────────────────────────────────────────
    path('stripe/checkout/', views.stripe_create_checkout, name='stripe_create_checkout'),
    path('stripe/success/', views.stripe_success, name='stripe_success'),
    path('stripe/cancel/', views.stripe_cancel, name='stripe_cancel'),
    path('stripe/webhook/', views.stripe_webhook, name='stripe_webhook'),

    # ── Suport / Knowledge base ───────────────────────────────────────────────
    path('suport/', views.suport_viewer, name='suport'),
    path('suport/<slug:slug>/', views.suport_articol, name='suport_articol'),
    path('suport/<slug:slug>/rating/', views.suport_articol_rating, name='suport_articol_rating'),

    # ── SaaS Admin intern ─────────────────────────────────────────────────────
    path('fioriuniti-admin/', views.saas_admin, name='saas_admin'),

    # ── Checklist organizare (5.3) ────────────────────────────────────────────
    path('checklist/', views.checklist_viewer, name='checklist'),
    path('checklist/api/', views.checklist_task_create, name='checklist_task_create'),
    path('checklist/api/<int:task_id>/', views.checklist_task_edit, name='checklist_task_edit'),
    path('checklist/suggestii/', views.checklist_generate_suggestions, name='checklist_suggestions'),
    path('checklist/reorder/', views.checklist_reorder, name='checklist_reorder'),

    # ── Timeline / Desfășurător (5.4) ─────────────────────────────────────────
    path('timeline/', views.timeline_viewer, name='timeline'),
    path('timeline/api/', views.timeline_moment_create, name='timeline_moment_create'),
    path('timeline/api/<int:moment_id>/', views.timeline_moment_edit, name='timeline_moment_edit'),
    path('timeline/pdf/', views.timeline_export_pdf, name='timeline_export_pdf'),
    path('inv/<str:slug_or_id>/timeline/', views.timeline_public, name='timeline_public'),

    # ── DJ Playlist (7.1) — dashboard + public ────────────────────────────────
    *rute_cu_flag("playlist", [
        path('playlist/', views.playlist_dashboard, name='playlist_dashboard'),
        path('playlist/<int:melodie_id>/sterge/', views.playlist_sterge_api, name='playlist_sterge'),
        path('playlist/export/csv/', views.playlist_export_csv, name='playlist_export_csv'),
        path('playlist/export/pdf/', views.playlist_export_pdf, name='playlist_export_pdf'),
        path('inv/<str:slug_or_id>/playlist/', views.playlist_public_api, name='playlist_public'),
        path('inv/<str:slug_or_id>/playlist/sugestie/', views.playlist_sugestie_api, name='playlist_sugestie'),
        path('inv/<str:slug_or_id>/playlist/<int:melodie_id>/vot/', views.playlist_vot_api, name='playlist_vot'),
    ]),

    # ── Sondaje (7.2) ─────────────────────────────────────────────────────────
    *rute_cu_flag("sondaje", [
        path('sondaje/', views.sondaje_dashboard, name='sondaje_dashboard'),
        path('sondaje/api/', views.sondaj_create, name='sondaj_create'),
        path('sondaje/api/<int:sondaj_id>/', views.sondaj_edit, name='sondaj_edit'),
        path('sondaje/export/csv/', views.sondaje_export_csv, name='sondaje_export_csv'),
        path('sondaje/export/pdf/', views.sondaje_export_pdf, name='sondaje_export_pdf'),
        path('inv/<str:slug_or_id>/sondaje/', views.sondaj_public_api, name='sondaj_public'),
        path('inv/<str:slug_or_id>/sondaje/<int:sondaj_id>/raspunde/', views.sondaj_raspunde_api, name='sondaj_raspunde'),
    ]),

    # ── eCard mulțumire (7.3) ─────────────────────────────────────────────────
    *rute_cu_flag("ecard", [
        path('ecard/', views.ecard_editor, name='ecard_editor'),
        path('ecard/api/', views.ecard_save_api, name='ecard_save'),
        path('ecard/broadcast/', views.ecard_broadcast_api, name='ecard_broadcast'),
        path('inv/<str:slug_or_id>/ecard/', views.ecard_public, name='ecard_public'),
    ]),

    # ── Dar digital (7.4) ────────────────────────────────────────────────────
    *rute_cu_flag("dar_digital", [
        path('dar-digital/', views.dar_digital_dashboard, name='dar_digital_dashboard'),
        path('dar-digital/config/', views.dar_digital_config_api, name='dar_digital_config'),
        path('dar-digital/webhook/', views.dar_digital_webhook, name='dar_digital_webhook'),
        path('inv/<str:slug_or_id>/dar/', views.dar_digital_public, name='dar_digital_public'),
        path('inv/<str:slug_or_id>/dar/intent/', views.dar_digital_create_intent, name='dar_digital_intent'),
    ]),

    # ── Wishlist (7.5) ────────────────────────────────────────────────────────
    *rute_cu_flag("wishlist", [
        path('wishlist/', views.wishlist_dashboard, name='wishlist_dashboard'),
        path('wishlist/api/', views.wishlist_produs_create, name='wishlist_produs_create'),
        path('wishlist/api/<int:produs_id>/', views.wishlist_produs_edit, name='wishlist_produs_edit'),
        path('wishlist/fetch-url/', views.wishlist_fetch_url_api, name='wishlist_fetch_url'),
        path('inv/<str:slug_or_id>/wishlist/', views.wishlist_public_api, name='wishlist_public'),
        path('inv/<str:slug_or_id>/wishlist/<int:produs_id>/rezerva/', views.wishlist_rezerva_api, name='wishlist_rezerva'),
    ]),

    # Transport & Cazare (5.5)
    *rute_cu_flag("transport", [
        path('transport/', views.transport_viewer, name='transport_editor'),
        path('transport/api/', views.transport_save_api, name='transport_save'),
        path('transport/hotel/', views.hotel_create_api, name='hotel_create'),
        path('transport/hotel/<int:hotel_id>/', views.hotel_edit_api, name='hotel_edit'),
        path('inv/<str:slug_or_id>/transport/', views.transport_public, name='transport_public'),
    ]),

    # Generator etichete (5.6)
    *rute_cu_flag("etichete", [
        path('etichete/', views.etichete_preview, name='etichete_preview'),
        path('etichete/pdf/', views.etichete_pdf, name='etichete_pdf'),
    ]),

    # Statistici complete (8.1)
    *rute_cu_flag("statistici_extinse", [
        path('stats/', views.stats_dashboard, name='stats_dashboard'),
    ]),

    # Raport post-eveniment (8.2)
    path('raport/', views.raport_eveniment, name='raport_eveniment'),
]
