from django.urls import path, include
from django.contrib.auth.views import (
    LogoutView,
    PasswordResetView,
    PasswordResetDoneView,
    PasswordResetConfirmView,
    PasswordResetCompleteView,
)
from . import views

urlpatterns = [
    # ── Pagini publice ──────────────────────────────────────────────────────
    path('', views.home_viewer, name='home'),
    path('contact/', views.contact_viewer, name='contact'),
    path('contact/submit/', views.contact_submit_api, name='contact_submit'),
    path('termeni/', views.terms_viewer, name='terms'),
    path('confidentialitate/', views.privacy_viewer, name='privacy'),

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

    # ── Autentificare socială (Google, Facebook, Apple) ──────────────────────
    path('social/', include('allauth.urls')),

    # ── Catalog / Șabloane ──────────────────────────────────────────────────
    path('catalog/', views.catalog_viewer, name='catalog'),
    path('catalog/model/<str:model>/', views.afisare_model, name='afisare_model'),
    path('catalog/aplica/<str:sablon>/', views.sablon_viewer, name='sablon'),

    # ── Dashboard ────────────────────────────────────────────────────────────
    path('dashboard/', views.dashboard_viewer, name='dashboard'),

    # ── Invitații (CRUD) ─────────────────────────────────────────────────────
    path('invitatie/creare/', views.InvitatieCreateView.as_view(), name='creare_invitatie'),
    path('invitatie/editare/', views.CreateViewInfo.as_view(), name='edit'),
    path('invitatie/sterge/<uuid:pk>/', views.InvitatieDeleteView.as_view(), name='sterge_invitatie'),
    path('invitatie/lista/', views.invitatiile_mele, name='invitatiile_mele'),

    # ── RSVP / Răspunsuri ────────────────────────────────────────────────────
    path('raspunsuri/', views.raspunsurile_mele, name='raspunsurile_mele'),

    # ── Galerie (zona autentificată) ──────────────────────────────────────────
    path('galerie/', views.galerie_foto_viewer, name='galerie_foto'),

    # ── Organizare mese ───────────────────────────────────────────────────────
    path('mese/', views.organizare_mese_viewer, name='organizare_mese'),
    path('mese/api/', views.organizare_mese_api, name='organizare_mese_api'),

    # ── Budget ────────────────────────────────────────────────────────────────
    path('buget/', views.budget_summary, name='budget_summary'),
    path('buget/export/', views.budget_export_summary, name='budget_export_summary'),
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

    # ── Invitație publică (link personalizat / UUID) ──────────────────────────
    path('inv/<str:slug_or_id>/', views.invitatie_publica_by_slug, name='inv_publica'),
    path('inv/<str:slug_or_id>/confirmare/', views.rsvp_confirmare, name='rsvp_confirmare'),

    # ── Galerie publică (invitați) ────────────────────────────────────────────
    path('galerie-publica/<str:slug_or_id>/', views.galerie_publica_viewer, name='galerie_publica'),
    path('galerie-publica/<str:slug_or_id>/mesaj/', views.galerie_publica_message_api, name='galerie_publica_mesaj'),
    path('galerie-publica/<str:slug_or_id>/acces/', views.galerie_publica_access_api, name='galerie_publica_acces'),
    path('galerie-publica/<str:slug_or_id>/media/', views.galerie_publica_media_api, name='galerie_publica_media'),
    path('galerie-publica/<str:slug_or_id>/upload/', views.galerie_publica_upload_api, name='galerie_publica_upload'),

    # ── Colaboratori ──────────────────────────────────────────────────────────
    path('colaboratori/', views.colaboratori_viewer, name='colaboratori'),
    path('colaboratori/invita/', views.colaborator_invita, name='colaborator_invita'),
    path('colaboratori/<int:collab_id>/rol/', views.colaborator_schimba_rol, name='colaborator_schimba_rol'),
    path('colaboratori/<int:collab_id>/sterge/', views.colaborator_sterge, name='colaborator_sterge'),
    path('colaboratori/accepta/<str:token>/', views.colaborator_accepta, name='colaborator_accepta'),

    # ── Setări cont ───────────────────────────────────────────────────────────
    path('cont/setari/', views.cont_setari, name='cont_setari'),
    path('cont/sterge/', views.cont_sterge, name='cont_sterge'),
    path('cont/export-date/', views.cont_export_date, name='cont_export_date'),
    path('cont/plati/', views.plati_viewer, name='plati'),
    path('cont/plati/<int:purchase_id>/factura/', views.factura_download, name='factura_download'),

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

    # ── SaaS Admin intern ─────────────────────────────────────────────────────
    path('nysa-admin/', views.saas_admin, name='saas_admin'),
]
