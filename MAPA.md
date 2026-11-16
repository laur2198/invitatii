# MAPA.md — harta proiectului fioriuniti

> **Generat automat** de `python manage.py genereaza_mapa`. Nu edita tabelele de mână:
> regenerează după orice schimbare de rute, view-uri, template-uri, modele sau statice.
> Doar secțiunea „📝 Note” de la final se scrie de mână și e păstrată la regenerare.
>
> Legendă rute: **View** = fișier:linia `def`/`class` (prin decoratori) · **Template-uri** și
> **Modele** = din codul view-ului și al serviciilor apelate (urmărite recursiv; `{…}` = parte dinamică) · **Servicii** = apelurile directe ale view-ului către funcții din
> `services/`, `notificari`, `emails`, `utils` · **CSS/JS** = din template-ul
> paginii și ce include (fără layout-ul părinte, vezi secțiunea Template-uri).
> Nu apar: admin-ul Django și rutele doar de dezvoltare (`/media/`, servit de Django cu DEBUG).

## Cuprins

**Rute pe funcționalități**

- [Pagini publice și blog](#f-public) — 9 rute
- [Autentificare](#f-autentificare) — 7 rute
- [Cont](#f-cont) — 4 rute
- [Onboarding](#f-onboarding) — 1 rute
- [Dashboard](#f-dashboard) — 2 rute
- [Notificări](#f-notificari) — 4 rute
- [Invitație, catalog și export](#f-invitatie) — 14 rute
- [RSVP, invitați și grupuri](#f-rsvp) — 9 rute
- [Galerie](#f-galerie) — 26 rute
- [Plan de mese](#f-mese) — 3 rute
- [Buget](#f-buget) — 13 rute
- [Checklist](#f-checklist) — 5 rute
- [Desfășurător](#f-desfasurator) — 5 rute
- [Colaboratori](#f-colaboratori) — 7 rute
- [Statistici invitație](#f-statistici) — 1 rute
- [Raport post-eveniment](#f-raport) — 1 rute
- [Plăți](#f-plati) — 8 rute
- [Suport](#f-suport) — 3 rute
- [Admin intern](#f-admin-intern) — 1 rute
- [Monitorizare (CSP, healthz)](#f-monitorizare) — 2 rute
- [PWA (service worker)](#f-pwa) — 1 rute
- [Playlist (ascuns la lansare)](#f-playlist) — 7 rute
- [Sondaje (ascuns la lansare)](#f-sondaje) — 7 rute
- [eCard (ascuns la lansare)](#f-ecard) — 4 rute
- [Dar digital (ascuns la lansare)](#f-dar-digital) — 5 rute
- [Wishlist (ascuns la lansare)](#f-wishlist) — 6 rute
- [Transport și cazare (ascuns la lansare)](#f-transport) — 5 rute
- [Etichete (ascuns la lansare)](#f-etichete) — 2 rute
- [Statistici extinse (ascuns la lansare)](#f-statistici-extinse) — 1 rute
- [SEO (sitemap, robots)](#f-seo) — 2 rute
- [Login social (django-allauth)](#f-social) — 32 rute

**Restul hărții**

- [Template-uri](#sectiune-sabloane)
- [Fișiere statice](#sectiune-statice)
- [Modele și relații](#sectiune-modele)
- [⚠️ Avertismente](#sectiune-avertismente)
- [📝 Note](#sectiune-note)

## Rute pe funcționalități

<a id="f-public"></a>
### Pagini publice și blog

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/` | `home` | core/views/public.py:49 | `index.html` | `GalleryMedia`<br>`Invitatie` | — | — | — |
| `/blog/` | `blog` | core/views/public.py:25 | `public/blog.html` | `ArticolBlog` | — | — | — |
| `/blog/<slug:slug>/` | `blog_articol` | core/views/public.py:39 | `public/blog_articol.html` | `ArticolBlog` | — | — | — |
| `/confidentialitate/` | `privacy` | core/views/public.py:62 | `legal/privacy.html` | — | — | — | — |
| `/contact/` | `contact` | core/views/public.py:66 | `contact.html` | — | — | — | — |
| `/contact/submit/` | `contact_submit` | core/views/public.py:71 | — | `ContactRequest` | — | `services.contact.date_din_cerere`<br>`services.contact.salveaza_si_anunta`<br>`services.contact.valideaza`<br>`services.limite.contact_limitat`<br>`services.turnstile.turnstile_valid` | — |
| `/despre/` | `despre` | core/views/public.py:21 | `public/despre.html` | — | — | — | — |
| `/galerie-foto/` | `galerie_landing` | core/views/public.py:16 | `public/galerie_landing.html` | `GalleryMedia` | — | — | — |
| `/termeni/` | `terms` | core/views/public.py:58 | `legal/terms.html` | — | — | — | — |

<a id="f-autentificare"></a>
### Autentificare

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/login/` | `login` | core/views/autentificare.py:64 | `login.html` | — | `LoginEmailForm` | `services.limite.login_limitat` | — |
| `/logout/` | `logout` | pachet: `django.contrib.auth.views.LogoutView` | `registration/logged_out.html (implicit pachet)` | — | — | — | — |
| `/parola/resetare/` | `password_reset` | core/views/autentificare.py:98 | `auth/password_reset.html`<br>`auth/password_reset_email.txt`<br>`auth/password_reset_subject.txt` | — | `PasswordResetForm` | `services.limite.resetare_limitata`<br>`services.turnstile.turnstile_valid` | — |
| `/parola/resetare/<uidb64>/<token>/` | `password_reset_confirm` | pachet: `django.contrib.auth.views.PasswordResetConfirmView` | `auth/password_reset_confirm.html` | — | — | — | — |
| `/parola/resetare/gata/` | `password_reset_complete` | pachet: `django.contrib.auth.views.PasswordResetCompleteView` | `auth/password_reset_complete.html` | — | — | — | — |
| `/parola/resetare/trimis/` | `password_reset_done` | pachet: `django.contrib.auth.views.PasswordResetDoneView` | `auth/password_reset_done.html` | — | — | — | — |
| `/register/` | `register` | core/views/autentificare.py:49 | `register.html` | — | `SignupForm` | — | — |

<a id="f-cont"></a>
### Cont

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/cont/export-date/` | `cont_export_date` | core/views/cont.py:91 | — | `ActivityLog`<br>`EventCollaborator`<br>`GalleryMedia`<br>`Invitatie`<br>`Purchase`<br>`Raspunsuri` | — | — | — |
| `/cont/setari/` | `cont_setari` | core/views/cont.py:28 | `utilizator/cont_setari.html` | `EmailAddress`<br>`Profile` | `AccountPasswordChangeForm`<br>`ProfileInfoForm` | `services.verificare_email.email_verificat` | — |
| `/cont/sterge/` | `cont_sterge` | core/views/cont.py:68 | `utilizator/cont_sterge.html` | `ActivityLog`<br>`BudgetItem`<br>`EmailAddress`<br>`EventCollaborator`<br>`GalleryMedia`<br>`Invitatie`<br>`Notificare`<br>`Profile`<br>`Purchase`<br>`Session`<br>`SocialAccount` | — | `services.cont.anonimizeaza_cont` | — |
| `/cont/verificare-email/` | `cont_retrimite_verificare` | core/views/cont.py:155 | — | `EmailAddress` | — | `services.verificare_email.email_verificat`<br>`services.verificare_email.trimite_verificare` | — |

<a id="f-onboarding"></a>
### Onboarding

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/cont/onboarding/` | `onboarding` | core/views/onboarding.py:11 | `onboarding/onboarding.html` | `EventCollaborator`<br>`Invitatie`<br>`Profile` | `OnboardingForm` | `services.onboarding.are_nevoie_de_onboarding`<br>`services.onboarding.cere_termeni`<br>`services.onboarding.finalizeaza`<br>`services.onboarding.marcheaza_terminat` | `onboarding/onboarding.css`<br>`onboarding/onboarding.js` |

<a id="f-dashboard"></a>
### Dashboard

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/dashboard/` | `dashboard` | core/views/dashboard.py:41 | `utilizator/dashboard.html` | `EventCollaborator`<br>`Invitatie`<br>`InvitatieView`<br>`Purchase`<br>`Raspunsuri` | — | `services.acces._get_accessible_events`<br>`services.pachete.poate_crea_invitatie` | — |
| `/dashboard/set-inv/` | `set_active_invitation` | core/views/dashboard.py:23 | — | `EventCollaborator`<br>`Invitatie` | — | `services.acces._get_accessible_events`<br>`services.parametri.uuid_valid` | — |

<a id="f-notificari"></a>
### Notificări

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/notificari/` | `notificari` | core/views/notificari.py:39 | `utilizator/notificari.html` | `Notificare` | — | — | — |
| `/notificari/<int:pk>/citit/` | `notificare_citita` | core/views/notificari.py:64 | — | `Notificare` | — | — | — |
| `/notificari/api/` | `notificari_api` | core/views/notificari.py:13 | — | `Notificare` | — | — | — |
| `/notificari/toate-citite/` | `notificari_toate_citite` | core/views/notificari.py:74 | — | `Notificare` | — | — | — |

<a id="f-invitatie"></a>
### Invitație, catalog și export

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/catalog/` | `catalog` | core/views/invitatie/catalog.py:31 | `catalog.html` | — | — | — | — |
| `/catalog/aplica/<str:sablon>/` | `sablon` | core/views/invitatie/catalog.py:160 | — | `EventCollaborator`<br>`Invitatie` | — | `services.acces._get_accessible_events`<br>`services.acces.user_has_perm`<br>`services.parametri.uuid_valid` | — |
| `/catalog/model/<str:model>/` | `afisare_model` | core/views/invitatie/catalog.py:136 | `modele/{…}` | — | — | — | — |
| `/inv/<str:slug_or_id>/` | `inv_publica` | core/views/invitatie/publica.py:23 | `404.html`<br>`modele/{…}`<br>`utilizator/inv_expirata.html`<br>`utilizator/inv_password.html` | `EventCollaborator`<br>`GalleryAccessToken`<br>`Invitatie`<br>`InvitatieView`<br>`Notificare`<br>`Plan`<br>`Purchase`<br>`Raspunsuri` | — | `services.invitatie_publica.e_expirata`<br>`services.invitatie_publica.gaseste_invitatia`<br>`services.invitatie_publica.inregistreaza_vizualizare`<br>`services.invitatie_publica.pagina_publica`<br>`services.invitatie_publica.rsvp_inchis`<br>`services.invitatie_publica.verifica_parola`<br>`services.publicare.e_previzualizare`<br>`services.publicare.vizibila`<br>`services.rsvp._process_rsvp_submission` | — |
| `/invitatie/<uuid:pk>/export/jpg/` | `export_jpg` | core/views/invitatie/export.py:31 | — | — | — | — | — |
| `/invitatie/<uuid:pk>/export/pdf/` | `export_pdf` | core/views/invitatie/export.py:80 | — | — | — | — | — |
| `/invitatie/<uuid:pk>/hub/` | `invitatie_hub` | core/views/invitatie/lista.py:76 | `utilizator/invitatie_hub.html` | `EventCollaborator`<br>`Invitatie`<br>`Plan`<br>`Purchase` | — | `services.acces._get_accessible_events`<br>`services.pachete.drepturi` | — |
| `/invitatie/<uuid:pk>/publica/` | `invitatie_publicare` | core/views/invitatie/publicare.py:13 | — | `EmailAddress`<br>`Invitatie`<br>`Plan`<br>`Purchase`<br>`Templates` | — | `services.oferte.oferta_galerie`<br>`services.publicare.publica` | — |
| `/invitatie/<uuid:pk>/retrage/` | `invitatie_retragere` | core/views/invitatie/publicare.py:30 | — | `Invitatie` | — | `services.publicare.retrage` | — |
| `/invitatie/autosave/` | `invitatie_autosave` | core/views/invitatie/editor.py:215 | — | `EventCollaborator`<br>`Invitatie` | — | `services.acces._get_accessible_events`<br>`services.acces.user_has_perm` | — |
| `/invitatie/creare/` | `creare_invitatie` | core/views/invitatie/editor.py:26 | `creare_invitatie.html` | `Invitatie`<br>`Purchase` | `InvitatieForm` | `services.pachete.poate_crea_invitatie` | — |
| `/invitatie/editare/` | `edit` | core/views/invitatie/editor.py:107 | `utilizator/info_nunta.html` | `EventCollaborator`<br>`Invitatie`<br>`Templates` | `InvitatieForm` | `services.acces._get_accessible_events`<br>`services.acces.user_has_perm`<br>`services.parametri.uuid_valid` | — |
| `/invitatie/lista/` | `invitatiile_mele` | core/views/invitatie/lista.py:10 | `utilizator/invitatiile_mele.html` | `EventCollaborator`<br>`Invitatie` | — | `services.acces._get_accessible_events` | — |
| `/invitatie/sterge/<uuid:pk>/` | `sterge_invitatie` | core/views/invitatie/editor.py:58 | `sterge_invitatie.html` | `Invitatie` | `Form` | — | — |

<a id="f-rsvp"></a>
### RSVP, invitați și grupuri

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/grupuri/` | `grupuri_dashboard` | core/views/invitati/grupuri.py:15 | `utilizator/grupuri.html` | `EventCollaborator`<br>`GrupInvitati`<br>`Invitatie`<br>`Raspunsuri` | — | `services.acces._get_accessible_events`<br>`services.acces.user_can_access_event` | — |
| `/grupuri/<int:pk>/` | `grup_detail` | core/views/invitati/grupuri.py:76 | `utilizator/grup_detail.html` | `EventCollaborator`<br>`GrupInvitati`<br>`Invitatie` | — | `services.acces.user_can_access_event` | — |
| `/inv/<str:slug_or_id>/confirmare/` | `rsvp_confirmare` | core/views/rsvp/public.py:28 | `rsvp_confirmare.html` | `EventCollaborator`<br>`GalleryAccessToken`<br>`Invitatie`<br>`Notificare`<br>`Plan`<br>`Purchase`<br>`Raspunsuri` | — | `services.invitatie_publica.e_expirata`<br>`services.invitatie_publica.rsvp_inchis`<br>`services.invitatie_publica.verifica_parola`<br>`services.publicare.e_previzualizare`<br>`services.publicare.vizibila`<br>`services.rsvp._process_rsvp_submission` | — |
| `/raspunsuri/` | `raspunsurile_mele` | core/views/rsvp/raspunsuri.py:36 | `raspunsurile_mele.html` | `EventCollaborator`<br>`GrupInvitati`<br>`Invitatie`<br>`Raspunsuri` | — | `services.acces._get_selected_event`<br>`services.raspunsuri.context_lista`<br>`services.raspunsuri.raspunsuri_filtrate` | — |
| `/raspunsuri/<int:pk>/editeaza/` | `edit_raspuns` | core/views/rsvp/actiuni.py:36 | — | `EventCollaborator`<br>`GrupInvitati`<br>`Invitatie`<br>`Raspunsuri` | — | `services.acces.user_can_access_event`<br>`services.rsvp._parse_positive_int` | — |
| `/raspunsuri/<int:pk>/prezent/` | `toggle_present` | core/views/rsvp/actiuni.py:86 | — | `ActivityLog`<br>`EventCollaborator`<br>`Invitatie`<br>`Raspunsuri` | — | `services.acces.user_can_access_event`<br>`services.activitate.log_activity` | — |
| `/raspunsuri/<int:pk>/sterge/` | `delete_raspuns` | core/views/rsvp/actiuni.py:25 | — | `ActivityLog`<br>`EventCollaborator`<br>`Invitatie`<br>`Raspunsuri` | — | `services.acces.user_can_access_event`<br>`services.activitate.log_activity` | — |
| `/raspunsuri/<int:raspuns_pk>/grup/<int:grup_pk>/` | `raspuns_toggle_grup` | core/views/invitati/grupuri.py:94 | — | `EventCollaborator`<br>`GrupInvitati`<br>`Invitatie`<br>`Raspunsuri` | — | `services.acces.user_can_access_event` | — |
| `/whatsapp/` | `whatsapp_generator` | core/views/invitati/whatsapp.py:57 | `utilizator/whatsapp.html` | `EventCollaborator`<br>`GrupInvitati`<br>`Invitatie`<br>`Raspunsuri` | — | `services.acces._get_accessible_events`<br>`services.parametri.uuid_valid` | — |

<a id="f-galerie"></a>
### Galerie

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/galerie-publica/<str:slug_or_id>/` | `galerie_publica` | core/views/galerie/public.py:42 | `404.html`<br>`public/gallery_public.html` | `GalleryAccessToken`<br>`GalleryMedia`<br>`Invitatie`<br>`Plan`<br>`Purchase` | — | `services.galerie_publica.context_galerie_publica`<br>`services.galerie_publica.galerie_deblocata`<br>`services.publicare.galerie_vizibila` | `public/galerie_upload_direct.js`<br>`public/gallery_public.css`<br>`public/gallery_public.js` |
| `/galerie-publica/<str:slug_or_id>/acces/` | `galerie_publica_access_api` | core/views/galerie/public.py:104 | — | `GalleryAccessToken`<br>`Invitatie`<br>`Plan`<br>`Purchase` | — | `services.galerie_cod.are_cod_in_sesiune`<br>`services.galerie_cod.poate_incarca`<br>`services.galerie_publica.e_organizator`<br>`services.publicare.galerie_vizibila` | — |
| `/galerie-publica/<str:slug_or_id>/auto-aprobare/` | `galerie_auto_aprobare` | core/views/galerie/moderare.py:65 | — | `Invitatie` | — | `services.acces._resolve_invitation` | — |
| `/galerie-publica/<str:slug_or_id>/cerere-stergere/` | `galerie_cerere_stergere` | core/views/galerie/moderare.py:109 | — | `CerereStergere`<br>`GalleryMedia`<br>`Invitatie`<br>`Plan`<br>`Purchase` | — | `services.publicare.galerie_vizibila` | — |
| `/galerie-publica/<str:slug_or_id>/cerere-stergere/<int:cerere_pk>/` | `galerie_cerere_stergere_procesa` | core/views/galerie/moderare.py:146 | — | `CerereStergere`<br>`Invitatie` | — | `services.acces._resolve_invitation`<br>`services.galerie.sterge_media` | — |
| `/galerie-publica/<str:slug_or_id>/cereri/` | `galerie_cereri_list` | core/views/galerie/moderare.py:188 | — | `CerereStergere`<br>`Invitatie` | — | `services.acces._resolve_invitation` | — |
| `/galerie-publica/<str:slug_or_id>/download-zip/` | `galerie_download_zip_guest` | core/views/galerie/export.py:74 | — | `GalleryAccessToken`<br>`GalleryMedia`<br>`Invitatie`<br>`Plan`<br>`Purchase` | — | `services.galerie_cod.token_permis`<br>`services.galerie_cod.tokenuri_din_browser`<br>`services.publicare.galerie_vizibila` | — |
| `/galerie-publica/<str:slug_or_id>/guestbook/` | `galerie_guestbook` | core/views/galerie/guestbook.py:22 | — | `GalleryAccessToken`<br>`GuestbookMessage`<br>`Invitatie`<br>`Plan`<br>`Purchase` | — | `services.galerie_publica.galerie_deblocata`<br>`services.publicare.galerie_vizibila` | — |
| `/galerie-publica/<str:slug_or_id>/guestbook/<int:mesaj_pk>/` | `galerie_guestbook_modereaza` | core/views/galerie/guestbook.py:80 | — | `GuestbookMessage`<br>`Invitatie` | — | `services.acces._resolve_invitation` | — |
| `/galerie-publica/<str:slug_or_id>/intra/` | `galerie_publica_intra` | core/views/galerie/intrare_qr.py:24 | — | `GalleryAccessToken`<br>`Invitatie`<br>`Plan`<br>`Purchase` | — | `services.galerie_cod.are_cod_in_sesiune`<br>`services.galerie_cod.intra_cu_numele`<br>`services.galerie_cod.seteaza_cookie`<br>`services.limite.galerie_intrare_limitata`<br>`services.publicare.galerie_vizibila` | — |
| `/galerie-publica/<str:slug_or_id>/media/` | `galerie_publica_media_api` | core/views/galerie/public.py:137 | — | `GalleryAccessToken`<br>`GalleryMedia`<br>`Invitatie`<br>`Plan`<br>`Purchase` | — | `services.galerie._get_gallery_media_page`<br>`services.galerie_publica.galerie_deblocata`<br>`services.publicare.galerie_vizibila`<br>`services.rsvp._parse_positive_int` | — |
| `/galerie-publica/<str:slug_or_id>/mesaj/` | `galerie_publica_message_api` | core/views/galerie/public.py:56 | — | `Invitatie` | — | `services.acces._resolve_invitation` | — |
| `/galerie-publica/<str:slug_or_id>/modereaza/` | `galerie_moderare` | core/views/galerie/moderare.py:21 | — | `ActivityLog`<br>`GalleryMedia`<br>`Invitatie` | — | `services.acces._resolve_invitation`<br>`services.activitate.log_activity`<br>`services.galerie.sterge_media` | — |
| `/galerie-publica/<str:slug_or_id>/pending/` | `galerie_pending` | core/views/galerie/moderare.py:87 | — | `GalleryMedia`<br>`Invitatie` | — | `services.acces._resolve_invitation`<br>`services.galerie._serialize_gallery_media` | — |
| `/galerie-publica/<str:slug_or_id>/upload-direct/` | `galerie_upload_direct_init` | core/views/galerie/upload_direct.py:69 | — | `GalleryMedia`<br>`Invitatie`<br>`PastrareGalerie`<br>`Plan` | — | `services.galerie_direct.initiaza` | — |
| `/galerie-publica/<str:slug_or_id>/upload-direct/anuleaza/` | `galerie_upload_direct_anuleaza` | core/views/galerie/upload_direct.py:106 | — | `GalleryMedia` | — | `services.galerie_direct.ale_autorului`<br>`services.galerie_direct.anuleaza` | — |
| `/galerie-publica/<str:slug_or_id>/upload-direct/confirma/` | `galerie_upload_direct_confirma` | core/views/galerie/upload_direct.py:84 | — | `GalleryMedia`<br>`Invitatie`<br>`Notificare` | — | `notificari.notifica_foto_noua`<br>`services.galerie_direct.ale_autorului`<br>`services.galerie_direct.confirma`<br>`services.utilizator.nume_afisat` | — |
| `/galerie-publica/<str:slug_or_id>/upload-guest/` | `galerie_publica_guest_upload` | core/views/galerie/upload.py:68 | — | `GalleryAccessToken`<br>`GalleryMedia`<br>`Invitatie`<br>`Notificare`<br>`PastrareGalerie`<br>`Plan`<br>`Purchase` | — | `notificari.notifica_foto_noua`<br>`services.galerie_upload.eroare_cerere`<br>`services.galerie_upload.fisiere_din_cerere`<br>`services.galerie_upload.salveaza_fisiere`<br>`services.galerie_upload.token_invitat`<br>`services.publicare.galerie_vizibila`<br>`services.turnstile.turnstile_valid` | — |
| `/galerie-publica/<str:slug_or_id>/upload/` | `galerie_publica_upload_api` | core/views/galerie/upload.py:45 | — | `GalleryMedia`<br>`Invitatie`<br>`Notificare`<br>`PastrareGalerie`<br>`Plan`<br>`Purchase` | — | `notificari.notifica_foto_noua`<br>`services.acces._resolve_invitation`<br>`services.galerie_upload.eroare_cerere`<br>`services.galerie_upload.fisiere_din_cerere`<br>`services.galerie_upload.salveaza_fisiere`<br>`services.utilizator.nume_afisat` | — |
| `/galerie/` | `galerie_foto` | core/views/galerie/organizator.py:21 | `utilizator/galerie_foto.html` | `EventCollaborator`<br>`Invitatie` | — | `services.acces._get_selected_event`<br>`services.galerie._gather_invitation_media` | — |
| `/galerie/<uuid:pk>/cod/regenereaza/` | `galerie_cod_regenereaza` | core/views/galerie/cod.py:23 | — | `Invitatie` | — | `services.galerie_cod.regenereaza` | — |
| `/galerie/<uuid:pk>/download-zip/` | `galerie_download_zip` | core/views/galerie/export.py:25 | — | `GalleryMedia`<br>`Invitatie` | — | — | — |
| `/galerie/<uuid:pk>/guestbook/print/` | `galerie_guestbook_print` | core/views/galerie/guestbook.py:116 | `utilizator/guestbook_print.html` | `GuestbookMessage`<br>`Invitatie` | — | — | — |
| `/galerie/<uuid:pk>/incarcari/` | `galerie_incarcari` | core/views/galerie/cod.py:37 | — | — | — | — | — |
| `/galerie/<uuid:pk>/qr/` | `galerie_qr` | core/views/galerie/organizator.py:82 | — | `Invitatie` | — | `services.galerie_cod.link_qr` | — |
| `/galerie/<uuid:pk>/statistici/` | `galerie_statistici` | core/views/galerie/organizator.py:127 | `utilizator/statistici_galerie.html` | `CerereStergere`<br>`GalleryMedia`<br>`GuestbookMessage`<br>`Invitatie` | — | — | — |

<a id="f-mese"></a>
### Plan de mese

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/mese/` | `organizare_mese` | core/views/mese/pagina.py:26 | `utilizator/organizare_mese.html` | `EventCollaborator`<br>`Invitatie`<br>`Raspunsuri`<br>`SeatingPlan` | — | `services.mese._compute_seating_summary`<br>`services.mese.invitati_confirmati`<br>`services.mese.plan_pentru`<br>`services.mese.poate_edita`<br>`services.mese.sincronizeaza` | — |
| `/mese/api/` | `organizare_mese_api` | core/views/mese/pagina.py:62 | — | `EventCollaborator`<br>`Invitatie`<br>`SeatingPlan` | — | `services.mese._compute_seating_summary`<br>`services.mese.plan_pentru`<br>`services.mese.poate_edita`<br>`services.mese.salveaza` | — |
| `/mese/pdf/` | `mese_export_pdf` | core/views/mese/export.py:16 | — | `EventCollaborator`<br>`Invitatie`<br>`SeatingPlan` | — | `services.acces._get_accessible_events`<br>`services.mese._compute_seating_summary`<br>`services.parametri.uuid_valid` | — |

<a id="f-buget"></a>
### Buget

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/buget/` | `budget_summary` | core/views/buget/sumar.py:16 | `dashboard/budget/summary.html` | `BudgetCategory`<br>`BudgetItem`<br>`EventCollaborator`<br>`Invitatie`<br>`Raspunsuri` | `BudgetCurrencyForm` | `services.acces._get_selected_event`<br>`services.acces.user_has_perm`<br>`services.buget._resolve_currency_code`<br>`services.buget.seed_categorii_implicite`<br>`services.buget.sumar_buget` | — |
| `/buget/categorie/<int:category_id>/` | `budget_category_detail` | core/views/buget/categorii.py:20 | `dashboard/budget/category_detail.html` | `BudgetCategory`<br>`EventCollaborator`<br>`Invitatie` | — | `services.acces._get_accessible_events`<br>`services.acces.user_has_perm`<br>`services.buget._resolve_currency_code` | — |
| `/buget/categorie/<int:category_id>/editare/` | `budget_category_edit` | core/views/buget/categorii.py:126 | `dashboard/budget/category_form.html` | `BudgetCategory`<br>`EventCollaborator`<br>`Invitatie` | `BudgetCategoryForm` | `services.acces._get_accessible_events`<br>`services.acces.user_has_perm`<br>`services.buget._resolve_currency_code` | — |
| `/buget/categorie/<int:category_id>/export/` | `budget_export_category` | core/views/buget/export.py:56 | — | `BudgetCategory`<br>`EventCollaborator`<br>`Invitatie` | — | `services.acces.user_has_perm`<br>`services.buget._resolve_currency_code`<br>`services.csv_sigur.writer` | — |
| `/buget/categorie/<int:category_id>/jos/` | `budget_category_move_down` | core/views/buget/categorii.py:202 | — | `BudgetCategory`<br>`EventCollaborator`<br>`Invitatie` | — | `services.acces.user_has_perm` | — |
| `/buget/categorie/<int:category_id>/sterge/` | `budget_category_delete` | core/views/buget/categorii.py:157 | `dashboard/budget/category_confirm_delete.html` | `BudgetCategory`<br>`EventCollaborator`<br>`Invitatie` | — | `services.acces._get_accessible_events`<br>`services.acces.user_has_perm` | — |
| `/buget/categorie/<int:category_id>/sus/` | `budget_category_move_up` | core/views/buget/categorii.py:186 | — | `BudgetCategory`<br>`EventCollaborator`<br>`Invitatie` | — | `services.acces.user_has_perm` | — |
| `/buget/categorie/noua/` | `budget_category_create` | core/views/buget/categorii.py:81 | `dashboard/budget/category_form.html` | `BudgetCategory`<br>`EventCollaborator`<br>`Invitatie` | `BudgetCategoryForm` | `services.acces._get_selected_event`<br>`services.acces.user_has_perm`<br>`services.buget._resolve_currency_code` | — |
| `/buget/export/` | `budget_export_summary` | core/views/buget/export.py:16 | — | `BudgetItem`<br>`EventCollaborator`<br>`Invitatie` | — | `services.acces._get_selected_event`<br>`services.acces.user_has_perm`<br>`services.buget._resolve_currency_code`<br>`services.csv_sigur.writer` | — |
| `/buget/export/pdf/` | `budget_export_pdf` | core/views/buget/export.py:93 | — | `BudgetCategory`<br>`BudgetItem`<br>`EventCollaborator`<br>`Invitatie` | — | `services.acces._get_selected_event`<br>`services.acces.user_has_perm`<br>`services.buget._resolve_currency_code`<br>`services.buget_pdf.pdf_buget` | — |
| `/buget/item/<int:item_id>/editare/` | `budget_item_edit` | core/views/buget/articole.py:52 | `dashboard/budget/item_form.html` | `BudgetItem`<br>`EventCollaborator`<br>`Invitatie` | `BudgetItemForm` | `services.acces._get_accessible_events`<br>`services.acces.user_has_perm` | — |
| `/buget/item/<int:item_id>/sterge/` | `budget_item_delete` | core/views/buget/articole.py:89 | `dashboard/budget/confirm_delete.html` | `BudgetItem`<br>`EventCollaborator`<br>`Invitatie` | — | `services.acces._get_accessible_events`<br>`services.acces.user_has_perm` | — |
| `/buget/item/nou/<int:category_id>/` | `budget_item_create` | core/views/buget/articole.py:16 | `dashboard/budget/item_form.html` | `BudgetCategory`<br>`EventCollaborator`<br>`Invitatie` | `BudgetItemForm` | `services.acces._get_accessible_events`<br>`services.acces.user_has_perm` | — |

<a id="f-checklist"></a>
### Checklist

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/checklist/` | `checklist` | core/views/checklist.py:21 | `utilizator/checklist.html` | `ChecklistTask`<br>`EventCollaborator`<br>`Invitatie` | — | `services.acces._get_selected_event` | — |
| `/checklist/api/` | `checklist_task_create` | core/views/checklist.py:63 | — | `ChecklistTask` | — | — | — |
| `/checklist/api/<int:task_id>/` | `checklist_task_edit` | core/views/checklist.py:96 | — | `ActivityLog`<br>`ChecklistTask`<br>`EventCollaborator`<br>`Invitatie` | — | `services.acces._get_accessible_events`<br>`services.activitate.log_activity` | — |
| `/checklist/reorder/` | `checklist_reorder` | core/views/checklist.py:154 | — | `ChecklistTask` | — | — | — |
| `/checklist/suggestii/` | `checklist_suggestions` | core/views/checklist.py:139 | — | — | — | `services.checklist.genereaza` | — |

<a id="f-desfasurator"></a>
### Desfășurător

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/inv/<str:slug_or_id>/timeline/` | `timeline_public` | core/views/desfasurator.py:235 | `utilizator/timeline_public.html` | `GalleryAccessToken`<br>`Invitatie`<br>`MomentEveniment` | — | `services.galerie_publica.galerie_deblocata`<br>`services.publicare.invitatie_vizibila` | — |
| `/timeline/` | `timeline` | core/views/desfasurator.py:23 | `utilizator/timeline.html` | `EventCollaborator`<br>`Invitatie`<br>`MomentEveniment` | — | `services.acces._get_selected_event` | — |
| `/timeline/api/` | `timeline_moment_create` | core/views/desfasurator.py:52 | — | `MomentEveniment` | — | — | — |
| `/timeline/api/<int:moment_id>/` | `timeline_moment_edit` | core/views/desfasurator.py:83 | — | `EventCollaborator`<br>`Invitatie`<br>`MomentEveniment` | — | `services.acces._get_accessible_events` | — |
| `/timeline/pdf/` | `timeline_export_pdf` | core/views/desfasurator.py:126 | — | `EventCollaborator`<br>`Invitatie`<br>`MomentEveniment` | — | `services.acces._get_selected_event` | — |

<a id="f-colaboratori"></a>
### Colaboratori

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/colaboratori/` | `colaboratori` | core/views/colaboratori/gestionare.py:27 | `utilizator/colaboratori.html` | `EventCollaborator`<br>`Invitatie` | — | `services.acces._get_selected_event`<br>`services.acces.user_has_perm` | — |
| `/colaboratori/<int:collab_id>/perms/` | `colaborator_perms` | core/views/colaboratori/gestionare.py:184 | — | `EventCollaborator`<br>`Invitatie` | — | `services.acces.user_has_perm` | — |
| `/colaboratori/<int:collab_id>/rol/` | `colaborator_schimba_rol` | core/views/colaboratori/gestionare.py:138 | — | `EventCollaborator`<br>`Invitatie` | — | `services.acces.user_has_perm` | — |
| `/colaboratori/<int:collab_id>/sterge/` | `colaborator_sterge` | core/views/colaboratori/gestionare.py:162 | — | `ActivityLog`<br>`EventCollaborator`<br>`Invitatie` | — | `services.acces.user_has_perm`<br>`services.activitate.log_activity` | — |
| `/colaboratori/accepta/<str:token>/` | `colaborator_accepta` | core/views/colaboratori/gestionare.py:211 | — | `EventCollaborator`<br>`Notificare` | — | `notificari.notifica_colaborator_acceptat` | — |
| `/colaboratori/activitate/` | `activitate_log` | core/views/colaboratori/activitate.py:9 | `utilizator/activitate.html` | `ActivityLog`<br>`EventCollaborator`<br>`Invitatie` | — | `services.acces._get_selected_event` | — |
| `/colaboratori/invita/` | `colaborator_invita` | core/views/colaboratori/gestionare.py:68 | — | `ActivityLog`<br>`EventCollaborator`<br>`Invitatie`<br>`Plan`<br>`Purchase` | — | `services.acces._get_accessible_events`<br>`services.acces.user_has_perm`<br>`services.activitate.log_activity`<br>`services.pachete.are_functie`<br>`services.pachete.mesaj_pachet_necesar`<br>`services.parametri.uuid_valid`<br>`services.utilizator.nume_afisat` | — |

<a id="f-statistici"></a>
### Statistici invitație

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/invitatie/<uuid:pk>/statistici/` | `invitatie_statistici` | core/views/statistici/invitatie.py:19 | `utilizator/statistici_invitatie.html` | `EventCollaborator`<br>`Invitatie`<br>`InvitatieView` | — | `services.acces._get_accessible_events` | `styles_utilizator/statistici_invitatie.css` |

<a id="f-raport"></a>
### Raport post-eveniment

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/raport/` | `raport_eveniment` | core/views/raport.py:27 | `utilizator/raport_eveniment.html` | `BudgetCategory`<br>`ChecklistTask`<br>`EventCollaborator`<br>`GalleryMedia`<br>`GuestbookMessage`<br>`Invitatie`<br>`InvitatieView`<br>`MelodieSugerate`<br>`MomentEveniment`<br>`ProdusWishlist`<br>`Raspunsuri` | — | `services.acces._get_selected_event` | — |

<a id="f-plati"></a>
### Plăți

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/cont/plati/` | `plati` | core/views/plati.py:181 | `utilizator/plati.html` | `Purchase` | — | — | — |
| `/cont/plati/<int:purchase_id>/factura/` | `factura_download` | core/views/plati.py:206 | `plata/factura.html` | `Purchase` | — | — | — |
| `/cont/plati/<int:purchase_id>/retrimite-bon/` | `plati_retrimite_bon` | core/views/plati.py:191 | — | `Notificare`<br>`Purchase` | — | `services.plati.trimite_bon` | — |
| `/preturi/` | `preturi` | core/views/plati.py:38 | `preturi.html` | `Plan`<br>`Purchase` | — | `services.oferte.oferta_galerie`<br>`services.oferte.oferta_sau_motiv`<br>`services.pachete.drepturi`<br>`services.parametri.uuid_valid` | — |
| `/stripe/cancel/` | `stripe_cancel` | core/views/plati.py:151 | `plata/cancel.html` | — | — | — | — |
| `/stripe/checkout/` | `stripe_create_checkout` | core/views/plati.py:62 | — | `EmailAddress`<br>`Invitatie`<br>`Notificare`<br>`Plan`<br>`Purchase` | — | `services.oferte.oferta`<br>`services.parametri.uuid_valid`<br>`services.plati.confirma_plata`<br>`services.plati.linii_checkout`<br>`services.utilizator.nume_afisat`<br>`services.verificare_email.poate_plati`<br>`services.verificare_email.trimite_verificare` | — |
| `/stripe/success/` | `stripe_success` | core/views/plati.py:127 | `plata/success.html` | `Notificare`<br>`Purchase` | — | `services.plati.confirma_plata` | — |
| `/stripe/webhook/` | `stripe_webhook` | core/views/plati.py:157 | — | `EvenimentStripe` | — | `services.plati.proceseaza_eveniment` | — |

<a id="f-suport"></a>
### Suport

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/suport/` | `suport` | core/views/suport.py:13 | `suport/index.html` | `SupportArticle`<br>`SupportCategory` | — | — | — |
| `/suport/<slug:slug>/` | `suport_articol` | core/views/suport.py:65 | `suport/articol.html` | `SupportArticle` | — | — | — |
| `/suport/<slug:slug>/rating/` | `suport_articol_rating` | core/views/suport.py:35 | — | `SupportArticle` | — | — | — |

<a id="f-admin-intern"></a>
### Admin intern

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/fioriuniti-admin/` | `saas_admin` | core/views/admin_intern.py:17 | `admin_saas/dashboard.html` | `Invitatie`<br>`Plan`<br>`Purchase`<br>`Raspunsuri` | — | — | — |

<a id="f-monitorizare"></a>
### Monitorizare (CSP, healthz)

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/csp-report/` | `csp_raport` | core/views/monitorizare.py:28 | — | — | — | — | — |
| `/healthz/` | `healthz` | core/views/monitorizare.py:91 | — | — | — | — | — |

<a id="f-pwa"></a>
### PWA (service worker)

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/sw.js` | `service_worker` | core/views/pwa.py:16 | — | — | — | — | — |

<a id="f-playlist"></a>
### Playlist (ascuns la lansare)

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/inv/<str:slug_or_id>/playlist/` | `playlist_public` | core/views/playlist.py:27 | — | `MelodieSugerate`<br>`VotMelodie` | — | — | — |
| `/inv/<str:slug_or_id>/playlist/<int:melodie_id>/vot/` | `playlist_vot` | core/views/playlist.py:66 | — | `MelodieSugerate`<br>`VotMelodie` | — | — | — |
| `/inv/<str:slug_or_id>/playlist/sugestie/` | `playlist_sugestie` | core/views/playlist.py:42 | — | `MelodieSugerate` | — | — | — |
| `/playlist/` | `playlist_dashboard` | core/views/playlist.py:91 | `utilizator/playlist.html` | `EventCollaborator`<br>`Invitatie`<br>`MelodieSugerate` | — | `services.acces._get_selected_event` | — |
| `/playlist/<int:melodie_id>/sterge/` | `playlist_sterge` | core/views/playlist.py:108 | — | `EventCollaborator`<br>`Invitatie`<br>`MelodieSugerate` | — | `services.acces._get_accessible_events` | — |
| `/playlist/export/csv/` | `playlist_export_csv` | core/views/playlist.py:118 | — | `EventCollaborator`<br>`Invitatie`<br>`MelodieSugerate` | — | `services.acces._get_selected_event`<br>`services.csv_sigur.writer` | — |
| `/playlist/export/pdf/` | `playlist_export_pdf` | core/views/playlist.py:136 | — | `EventCollaborator`<br>`Invitatie`<br>`MelodieSugerate` | — | `services.acces._get_selected_event` | — |

<a id="f-sondaje"></a>
### Sondaje (ascuns la lansare)

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/inv/<str:slug_or_id>/sondaje/` | `sondaj_public` | core/views/sondaje.py:103 | — | `RaspunsSondaj`<br>`Sondaj` | — | — | — |
| `/inv/<str:slug_or_id>/sondaje/<int:sondaj_id>/raspunde/` | `sondaj_raspunde` | core/views/sondaje.py:127 | — | `OptiuneSondaj`<br>`RaspunsSondaj`<br>`Sondaj` | — | — | — |
| `/sondaje/` | `sondaje_dashboard` | core/views/sondaje.py:41 | `utilizator/sondaje.html` | `EventCollaborator`<br>`Invitatie`<br>`Sondaj` | — | `services.acces._get_selected_event` | — |
| `/sondaje/api/` | `sondaj_create` | core/views/sondaje.py:58 | — | `OptiuneSondaj`<br>`Sondaj` | — | — | — |
| `/sondaje/api/<int:sondaj_id>/` | `sondaj_edit` | core/views/sondaje.py:80 | — | `EventCollaborator`<br>`Invitatie`<br>`Sondaj` | — | `services.acces._get_accessible_events` | — |
| `/sondaje/export/csv/` | `sondaje_export_csv` | core/views/sondaje.py:170 | — | `EventCollaborator`<br>`Invitatie`<br>`RaspunsSondaj`<br>`Sondaj` | — | `services.acces._get_selected_event`<br>`services.csv_sigur.writer` | — |
| `/sondaje/export/pdf/` | `sondaje_export_pdf` | core/views/sondaje.py:204 | — | `EventCollaborator`<br>`Invitatie`<br>`RaspunsSondaj`<br>`Sondaj` | — | `services.acces._get_selected_event` | — |

<a id="f-ecard"></a>
### eCard (ascuns la lansare)

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/ecard/` | `ecard_editor` | core/views/ecard.py:16 | `utilizator/ecard_editor.html` | `EventCollaborator`<br>`GalleryMedia`<br>`Invitatie` | — | `services.acces._get_selected_event` | — |
| `/ecard/api/` | `ecard_save` | core/views/ecard.py:35 | — | `EventCollaborator`<br>`Invitatie` | — | `services.acces._get_selected_event` | — |
| `/ecard/broadcast/` | `ecard_broadcast` | core/views/ecard.py:56 | `emails/ecard_broadcast.html` | `EventCollaborator`<br>`Invitatie`<br>`Raspunsuri` | — | `emails.send_ecard_broadcast`<br>`services.acces._get_selected_event` | — |
| `/inv/<str:slug_or_id>/ecard/` | `ecard_public` | core/views/ecard.py:70 | `utilizator/ecard_public.html` | `Invitatie` | — | — | — |

<a id="f-dar-digital"></a>
### Dar digital (ascuns la lansare)

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/dar-digital/` | `dar_digital_dashboard` | core/views/dar_digital.py:36 | `utilizator/dar_digital.html` | `DarDigital`<br>`DaruriPrimite`<br>`EventCollaborator`<br>`Invitatie` | — | `services.acces._get_selected_event` | — |
| `/dar-digital/config/` | `dar_digital_config` | core/views/dar_digital.py:57 | — | `DarDigital`<br>`EventCollaborator`<br>`Invitatie` | — | `services.acces._get_selected_event` | — |
| `/dar-digital/webhook/` | `dar_digital_webhook` | core/views/dar_digital.py:184 | — | `DaruriPrimite` | — | — | — |
| `/inv/<str:slug_or_id>/dar/` | `dar_digital_public` | core/views/dar_digital.py:82 | `public/dar_digital_public.html` | `DarDigital` | — | — | — |
| `/inv/<str:slug_or_id>/dar/intent/` | `dar_digital_intent` | core/views/dar_digital.py:100 | — | `DarDigital`<br>`DaruriPrimite` | — | — | — |

<a id="f-wishlist"></a>
### Wishlist (ascuns la lansare)

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/inv/<str:slug_or_id>/wishlist/` | `wishlist_public` | core/views/wishlist.py:112 | — | `ProdusWishlist` | — | — | — |
| `/inv/<str:slug_or_id>/wishlist/<int:produs_id>/rezerva/` | `wishlist_rezerva` | core/views/wishlist.py:119 | — | `ProdusWishlist` | — | — | — |
| `/wishlist/` | `wishlist_dashboard` | core/views/wishlist.py:41 | `utilizator/wishlist.html` | `EventCollaborator`<br>`Invitatie`<br>`ProdusWishlist` | — | `services.acces._get_selected_event` | — |
| `/wishlist/api/` | `wishlist_produs_create` | core/views/wishlist.py:59 | — | `ProdusWishlist` | — | — | — |
| `/wishlist/api/<int:produs_id>/` | `wishlist_produs_edit` | core/views/wishlist.py:83 | — | `EventCollaborator`<br>`Invitatie`<br>`ProdusWishlist` | — | `services.acces._get_accessible_events` | — |
| `/wishlist/fetch-url/` | `wishlist_fetch_url` | core/views/wishlist.py:143 | — | — | — | — | — |

<a id="f-transport"></a>
### Transport și cazare (ascuns la lansare)

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/inv/<str:slug_or_id>/transport/` | `transport_public` | core/views/transport.py:103 | `public/transport_public.html` | `Invitatie` | — | — | — |
| `/transport/` | `transport_editor` | core/views/transport.py:28 | `utilizator/transport_editor.html` | `EventCollaborator`<br>`Invitatie`<br>`TransportInfo` | — | `services.acces._get_selected_event` | — |
| `/transport/api/` | `transport_save` | core/views/transport.py:45 | — | `TransportInfo` | — | — | — |
| `/transport/hotel/` | `hotel_create` | core/views/transport.py:65 | — | `HotelRecomandat`<br>`TransportInfo` | — | — | — |
| `/transport/hotel/<int:hotel_id>/` | `hotel_edit` | core/views/transport.py:92 | — | `EventCollaborator`<br>`HotelRecomandat`<br>`Invitatie` | — | `services.acces._get_accessible_events` | — |

<a id="f-etichete"></a>
### Etichete (ascuns la lansare)

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/etichete/` | `etichete_preview` | core/views/etichete.py:57 | `utilizator/etichete.html` | `EventCollaborator`<br>`Invitatie` | — | `services.acces._get_selected_event` | — |
| `/etichete/pdf/` | `etichete_pdf` | core/views/etichete.py:72 | — | `EventCollaborator`<br>`Invitatie` | — | `services.acces._get_selected_event` | — |

<a id="f-statistici-extinse"></a>
### Statistici extinse (ascuns la lansare)

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/stats/` | `stats_dashboard` | core/views/statistici/extinse.py:25 | `utilizator/stats_dashboard.html` | `BudgetCategory`<br>`ChecklistTask`<br>`EventCollaborator`<br>`GalleryMedia`<br>`GrupInvitati`<br>`Invitatie`<br>`InvitatieView`<br>`Raspunsuri` | — | `services.acces._get_selected_event` | — |

<a id="f-seo"></a>
### SEO (sitemap, robots)

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/robots.txt` | `robots` | pachet: `django.views.generic.base.TemplateView` | `robots.txt` | — | — | — | — |
| `/sitemap.xml` | `django.contrib.sitemaps.views.sitemap` | pachet: `django.contrib.sitemaps.views.sitemap` | — | — | — | — | — |

<a id="f-social"></a>
### Login social (django-allauth)

32 rute din pachet extern, sub `/social/`. Doar URL și nume (view-urile nu sunt codul nostru).

| URL | Nume |
|---|---|
| `/social/3rdparty/` | `socialaccount_connections` |
| `/social/3rdparty/login/cancelled/` | `socialaccount_login_cancelled` |
| `/social/3rdparty/login/error/` | `socialaccount_login_error` |
| `/social/3rdparty/signup/` | `socialaccount_signup` |
| `/social/confirm-email/` | `account_email_verification_sent` |
| `/social/confirm-email/(?P<key>[-:\w]+)/` | `account_confirm_email` |
| `/social/email/` | `account_email` |
| `/social/facebook/login/` | `facebook_login` |
| `/social/facebook/login/callback/` | `facebook_callback` |
| `/social/facebook/login/token/` | `facebook_login_by_token` |
| `/social/google/login/` | `google_login` |
| `/social/google/login/callback/` | `google_callback` |
| `/social/google/login/token/` | `google_login_by_token` |
| `/social/inactive/` | `account_inactive` |
| `/social/login/` | — |
| `/social/login/` | `account_login` |
| `/social/login/code/confirm/` | `account_confirm_login_code` |
| `/social/logout/` | `account_logout` |
| `/social/password/change/` | `account_change_password` |
| `/social/password/reset/` | — |
| `/social/password/reset/` | `account_reset_password` |
| `/social/password/reset/done/` | `account_reset_password_done` |
| `/social/password/reset/key/(?P<uidb36>[0-9A-Za-z]+)-(?P<key>.+)/` | `account_reset_password_from_key` |
| `/social/password/reset/key/done/` | `account_reset_password_from_key_done` |
| `/social/password/set/` | `account_set_password` |
| `/social/reauthenticate/` | `account_reauthenticate` |
| `/social/signup/` | — |
| `/social/signup/` | `account_signup` |
| `/social/social/connections/` | — |
| `/social/social/login/cancelled/` | — |
| `/social/social/login/error/` | — |
| `/social/social/signup/` | — |

<a id="sectiune-sabloane"></a>
## Template-uri

`modele/*.html` = **ales dinamic** din `Templates.template_url` (DB), nu dintr-o rută fixă.

| Template | Linii | Extends | Include | CSS/JS | Note |
|---|---|---|---|---|---|
| `404.html` | 27 | `base.html` | — | — | — |
| `500.html` | 27 | — | — | — | — |
| `admin_saas/dashboard.html` | 113 | `base.html` | — | — | — |
| `auth/password_reset.html` | 144 | `base.html` | `partials/turnstile.html` | — | — |
| `auth/password_reset_complete.html` | 36 | `base.html` | — | — | — |
| `auth/password_reset_confirm.html` | 104 | `base.html` | — | — | — |
| `auth/password_reset_done.html` | 40 | `base.html` | — | — | — |
| `auth/password_reset_email.txt` | 13 | — | — | — | — |
| `auth/password_reset_subject.txt` | 1 | — | — | — | — |
| `base.html` | 422 | — | — | `pwa/inregistrare.js`<br>`scripts/site.js` | ⚠️ peste 250 linii |
| `catalog.html` | 611 | `base.html` | — | — | ⚠️ peste 250 linii |
| `contact.html` | 464 | `base.html` | `partials/turnstile.html` | — | ⚠️ peste 250 linii |
| `creare_invitatie.html` | 10 | `utilizator/info_nunta.html` | — | — | — |
| `dashboard/budget/category_confirm_delete.html` | 87 | `utilizator/base_dashboard.html` | — | — | — |
| `dashboard/budget/category_detail.html` | 243 | `utilizator/base_dashboard.html` | — | — | — |
| `dashboard/budget/category_form.html` | 117 | `utilizator/base_dashboard.html` | — | — | — |
| `dashboard/budget/confirm_delete.html` | 85 | `utilizator/base_dashboard.html` | — | — | — |
| `dashboard/budget/item_form.html` | 178 | `utilizator/base_dashboard.html` | — | — | — |
| `dashboard/budget/summary.html` | 818 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `emails/account_deleted.html` | 11 | `emails/base_email.html` | — | — | — |
| `emails/base_email.html` | 36 | — | — | — | — |
| `emails/collaborator_invite.html` | 10 | `emails/base_email.html` | — | — | — |
| `emails/dar_receipt.html` | 29 | `emails/base_email.html` | — | — | — |
| `emails/ecard_broadcast.html` | 26 | `emails/base_email.html` | — | — | — |
| `emails/pastrare_galerie.html` | 16 | `emails/base_email.html` | — | — | — |
| `emails/payment_receipt.html` | 30 | `emails/base_email.html` | — | — | — |
| `emails/raport_post_eveniment.html` | 87 | `emails/base_email.html` | — | — | — |
| `emails/rsvp_notification.html` | 32 | `emails/base_email.html` | — | — | — |
| `emails/welcome.html` | 15 | `emails/base_email.html` | — | — | — |
| `footermodele.html` | 50 | — | — | `preview_templates_css/footer_preview.css` | — |
| `galerie/partials/cod_qr.html` | 25 | — | — | — | — |
| `index.html` | 1745 | `base.html` | — | — | ⚠️ peste 250 linii |
| `legal/privacy.html` | 286 | `base.html` | — | — | ⚠️ peste 250 linii |
| `legal/terms.html` | 283 | `base.html` | — | — | ⚠️ peste 250 linii |
| `login.html` | 315 | `base.html` | — | — | ⚠️ peste 250 linii |
| `modele/_public_head.html` | 14 | — | — | — | — |
| `modele/_public_nav.html` | 133 | — | `modele/partials/mesaje.html` | `public/mesaje.js`<br>`public/public_shell.css` | — |
| `modele/aniversare_bloom.html` | 184 | — | `modele/_public_head.html`<br>`modele/_public_nav.html`<br>`modele/partials/gallery_strip.html`<br>`modele/partials/rsvp_form.html` | `preview_templates_css/aniversare_bloom.css` | ales dinamic (DB) |
| `modele/aniversare_garden.html` | 197 | — | `modele/_public_head.html`<br>`modele/_public_nav.html`<br>`modele/partials/gallery_strip.html`<br>`modele/partials/rsvp_form.html` | `preview_templates_css/aniversare_garden.css` | ales dinamic (DB) |
| `modele/aniversare_noir.html` | 169 | — | `modele/_public_head.html`<br>`modele/_public_nav.html`<br>`modele/partials/gallery_strip.html`<br>`modele/partials/rsvp_form.html` | `preview_templates_css/aniversare_noir.css` | ales dinamic (DB) |
| `modele/belvedere_nocturn.html` | 285 | — | `footermodele.html`<br>`modele/_public_head.html`<br>`modele/_public_nav.html`<br>`modele/partials/gallery_strip.html`<br>`modele/partials/rsvp_form.html` | `preview_templates_css/belvedere_nocturn.css`<br>`scripts/preview.js` | ales dinamic (DB)<br>⚠️ peste 250 linii |
| `modele/botez_nour.html` | 163 | — | `modele/_public_head.html`<br>`modele/_public_nav.html`<br>`modele/partials/gallery_strip.html`<br>`modele/partials/rsvp_form.html` | `preview_templates_css/botez_nour.css` | ales dinamic (DB) |
| `modele/botez_pearl.html` | 164 | — | `modele/_public_head.html`<br>`modele/_public_nav.html`<br>`modele/partials/gallery_strip.html`<br>`modele/partials/rsvp_form.html` | `preview_templates_css/botez_pearl.css` | ales dinamic (DB) |
| `modele/celestial_midnight.html` | 215 | — | `modele/_public_head.html`<br>`modele/_public_nav.html`<br>`modele/partials/gallery_strip.html`<br>`modele/partials/rsvp_form.html` | `preview_templates_css/celestial_midnight.css` | ales dinamic (DB) |
| `modele/editorial_noir.html` | 204 | — | `modele/_public_head.html`<br>`modele/_public_nav.html`<br>`modele/partials/gallery_strip.html`<br>`modele/partials/rsvp_form.html` | `preview_templates_css/editorial_noir.css` | ales dinamic (DB) |
| `modele/majorat_elegance.html` | 153 | — | `modele/_public_head.html`<br>`modele/_public_nav.html`<br>`modele/partials/gallery_strip.html`<br>`modele/partials/rsvp_form.html` | `preview_templates_css/majorat_elegance.css` | ales dinamic (DB) |
| `modele/majorat_neon.html` | 146 | — | `modele/_public_head.html`<br>`modele/_public_nav.html`<br>`modele/partials/gallery_strip.html`<br>`modele/partials/rsvp_form.html` | `preview_templates_css/majorat_neon.css` | ales dinamic (DB) |
| `modele/nunta_minimalist.html` | 200 | — | `modele/_public_head.html`<br>`modele/_public_nav.html`<br>`modele/partials/gallery_strip.html`<br>`modele/partials/rsvp_form.html` | `preview_templates_css/nunta_minimalist.css` | ales dinamic (DB) |
| `modele/partials/gallery_strip.html` | 32 | — | — | — | — |
| `modele/partials/mesaje.html` | 17 | — | — | — | — |
| `modele/partials/rsvp_form.html` | 233 | — | `modele/partials/mesaje.html`<br>`partials/turnstile.html` | — | — |
| `modele/riviera_blush.html` | 206 | — | `modele/_public_head.html`<br>`modele/_public_nav.html`<br>`modele/partials/gallery_strip.html`<br>`modele/partials/rsvp_form.html` | `preview_templates_css/riviera_blush.css` | ales dinamic (DB) |
| `modele/sage_botanical.html` | 240 | — | `modele/_public_head.html`<br>`modele/_public_nav.html`<br>`modele/partials/gallery_strip.html`<br>`modele/partials/rsvp_form.html` | `preview_templates_css/sage_botanical.css` | ales dinamic (DB) |
| `modele/velvet_ivory.html` | 261 | — | `modele/_public_head.html`<br>`modele/_public_nav.html`<br>`modele/partials/gallery_strip.html`<br>`modele/partials/rsvp_form.html` | `preview_templates_css/velvet_ivory.css` | ales dinamic (DB)<br>⚠️ peste 250 linii |
| `onboarding/onboarding.html` | 72 | `base.html` | `onboarding/partials/camp.html` | `onboarding/onboarding.css`<br>`onboarding/onboarding.js` | — |
| `onboarding/partials/camp.html` | 5 | — | — | — | — |
| `pachete/necesar.html` | 27 | `base.html` | — | — | — |
| `partials/turnstile.html` | 5 | — | — | — | — |
| `plata/cancel.html` | 113 | `base.html` | — | — | — |
| `plata/factura.html` | 86 | — | — | — | — |
| `plata/success.html` | 132 | `base.html` | — | — | — |
| `preturi.html` | 496 | `base.html` | — | — | ⚠️ peste 250 linii |
| `public/blog.html` | 162 | `base.html` | — | — | — |
| `public/blog_articol.html` | 128 | `base.html` | — | — | — |
| `public/dar_digital_public.html` | 188 | — | — | — | — |
| `public/despre.html` | 138 | `base.html` | — | — | — |
| `public/galerie_cod_invalid.html` | 19 | `base.html` | — | — | — |
| `public/galerie_landing.html` | 178 | `base.html` | — | — | — |
| `public/gallery_public.html` | 256 | — | `partials/turnstile.html` | `public/galerie_upload_direct.js`<br>`public/gallery_public.css`<br>`public/gallery_public.js` | ⚠️ peste 250 linii |
| `public/transport_public.html` | 103 | — | — | — | — |
| `raspunsurile_mele.html` | 932 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `register.html` | 296 | `base.html` | `partials/turnstile.html` | — | ⚠️ peste 250 linii |
| `robots.txt` | 30 | — | — | — | — |
| `rsvp_confirmare.html` | 185 | — | — | — | — |
| `sterge_invitatie.html` | 125 | `base.html` | — | — | — |
| `suport/articol.html` | 397 | `base.html` | — | — | ⚠️ peste 250 linii |
| `suport/index.html` | 314 | `base.html` | — | — | ⚠️ peste 250 linii |
| `utilizator/activitate.html` | 123 | `utilizator/base_dashboard.html` | — | — | — |
| `utilizator/base_dashboard.html` | 466 | — | `utilizator/includes/sidebar.html` | `pwa/inregistrare.js`<br>`styles_utilizator/base_dashboard.css` | ⚠️ peste 250 linii |
| `utilizator/checklist.html` | 572 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `utilizator/colaboratori.html` | 637 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `utilizator/cont_setari.html` | 419 | `utilizator/base_dashboard.html` | `utilizator/partials/confirmare_email.html` | — | ⚠️ peste 250 linii |
| `utilizator/cont_sterge.html` | 187 | `utilizator/base_dashboard.html` | — | — | — |
| `utilizator/dar_digital.html` | 494 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `utilizator/dashboard.html` | 783 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `utilizator/ecard_editor.html` | 437 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `utilizator/ecard_public.html` | 93 | — | — | — | — |
| `utilizator/etichete.html` | 80 | `utilizator/base_dashboard.html` | — | — | — |
| `utilizator/galerie_foto.html` | 717 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `utilizator/grup_detail.html` | 227 | `utilizator/base_dashboard.html` | — | — | — |
| `utilizator/grupuri.html` | 519 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `utilizator/guestbook_print.html` | 213 | — | — | — | — |
| `utilizator/includes/sidebar.html` | 580 | — | — | — | ⚠️ peste 250 linii |
| `utilizator/info_nunta.html` | 1325 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `utilizator/inv_expirata.html` | 119 | — | — | — | — |
| `utilizator/inv_password.html` | 197 | — | — | — | — |
| `utilizator/invitatie_hub.html` | 515 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `utilizator/invitatiile_mele.html` | 475 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `utilizator/notificari.html` | 81 | `utilizator/base_dashboard.html` | — | — | — |
| `utilizator/organizare_mese.html` | 1229 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `utilizator/partials/confirmare_email.html` | 13 | — | — | — | — |
| `utilizator/plati.html` | 348 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `utilizator/playlist.html` | 350 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `utilizator/raport_eveniment.html` | 191 | `utilizator/base_dashboard.html` | — | — | — |
| `utilizator/sondaje.html` | 593 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `utilizator/statistici_galerie.html` | 259 | `utilizator/base_dashboard.html` | `galerie/partials/cod_qr.html` | — | ⚠️ peste 250 linii |
| `utilizator/statistici_invitatie.html` | 255 | `utilizator/base_dashboard.html` | — | `styles_utilizator/statistici_invitatie.css` | ⚠️ peste 250 linii |
| `utilizator/stats_dashboard.html` | 272 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `utilizator/timeline.html` | 487 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `utilizator/timeline_public.html` | 78 | — | — | — | — |
| `utilizator/transport_editor.html` | 677 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `utilizator/whatsapp.html` | 424 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `utilizator/wishlist.html` | 575 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |

<a id="sectiune-statice"></a>
## Fișiere statice

Toate fișierele din `core/static/`. „Referit din” = fișierele care conțin calea sau numele.

| Fișier | KB | Referit din |
|---|---|---|
| `favicon.svg` | 0.2 | `core/static/manifest.json`<br>`core/templates/base.html`<br>`core/templates/index.html`<br>`core/templates/utilizator/base_dashboard.html` |
| `img/placeholder-4x3.png` | 4.4 | `core/templates/public/blog.html` |
| `manifest.json` | 1.0 | `core/templates/base.html`<br>`core/templates/utilizator/base_dashboard.html` |
| `og-image.png` | 15.7 | `core/templates/catalog.html`<br>`core/templates/contact.html`<br>`core/templates/index.html`<br>`core/templates/preturi.html` |
| `onboarding/onboarding.css` | 2.0 | `core/templates/onboarding/onboarding.html` |
| `onboarding/onboarding.js` | 0.7 | `core/templates/onboarding/onboarding.html` |
| `preview_templates_css/aniversare_bloom.css` | 7.1 | `core/templates/modele/aniversare_bloom.html` |
| `preview_templates_css/aniversare_garden.css` | 8.7 | `core/templates/modele/aniversare_garden.html` |
| `preview_templates_css/aniversare_noir.css` | 7.7 | `core/templates/modele/aniversare_noir.html` |
| `preview_templates_css/belvedere_nocturn.css` | 9.2 | `core/templates/modele/belvedere_nocturn.html` |
| `preview_templates_css/botez_nour.css` | 7.3 | `core/templates/modele/botez_nour.html` |
| `preview_templates_css/botez_pearl.css` | 7.0 | `core/templates/modele/botez_pearl.html` |
| `preview_templates_css/celestial_midnight.css` | 14.4 | `core/templates/modele/celestial_midnight.html` |
| `preview_templates_css/editorial_noir.css` | 12.5 | `core/templates/modele/editorial_noir.html` |
| `preview_templates_css/footer_preview.css` | 2.9 | `core/templates/footermodele.html` |
| `preview_templates_css/majorat_elegance.css` | 6.8 | `core/templates/modele/majorat_elegance.html` |
| `preview_templates_css/majorat_neon.css` | 7.8 | `core/templates/modele/majorat_neon.html` |
| `preview_templates_css/nunta_minimalist.css` | 8.5 | `core/templates/modele/nunta_minimalist.html` |
| `preview_templates_css/riviera_blush.css` | 11.4 | `core/templates/modele/riviera_blush.html` |
| `preview_templates_css/sage_botanical.css` | 14.0 | `core/templates/modele/sage_botanical.html` |
| `preview_templates_css/velvet_ivory.css` | 12.7 | `core/templates/modele/velvet_ivory.html` |
| `public/galerie_upload_direct.js` | 4.6 | `core/templates/public/gallery_public.html` |
| `public/gallery_public.css` | 12.6 | `core/templates/public/gallery_public.html` |
| `public/gallery_public.js` | 42.5 | `core/templates/public/gallery_public.html` |
| `public/mesaje.js` | 0.6 | `core/templates/modele/_public_nav.html`<br>`core/templates/modele/partials/mesaje.html` |
| `public/public_shell.css` | 12.7 | `core/templates/modele/_public_nav.html` |
| `pwa/apple-touch-icon.png` | 1.4 | `core/templates/base.html`<br>`core/templates/utilizator/base_dashboard.html` |
| `pwa/icon-192.png` | 1.5 | `core/static/manifest.json` |
| `pwa/icon-512.png` | 4.0 | `core/static/manifest.json` |
| `pwa/icon-maskable-512.png` | 3.4 | `core/static/manifest.json` |
| `pwa/inregistrare.js` | 0.3 | `core/templates/base.html`<br>`core/templates/utilizator/base_dashboard.html` |
| `pwa/sw.js` | 1.6 | `core/static/pwa/inregistrare.js`<br>`core/urls/pwa.py`<br>`core/views/pwa.py` |
| `scripts/preview.js` | 2.4 | `core/templates/modele/belvedere_nocturn.html` |
| `scripts/site.js` | 5.3 | `core/templates/base.html` |
| `styles_utilizator/base_dashboard.css` | 35.6 | `core/templates/utilizator/base_dashboard.html` |
| `styles_utilizator/statistici_invitatie.css` | 4.4 | `core/templates/utilizator/statistici_invitatie.html` |

<a id="sectiune-modele"></a>
## Modele și relații

| Model | Definit în | Relații (câmp → țintă, tip, on_delete, related_name) |
|---|---|---|
| `ActivityLog` | core/models/colaboratori.py:135 | `invitation` → `Invitatie` (FK, CASCADE, `activity_logs`)<br>`user` → `User` (FK, SET_NULL, `activity_logs`) |
| `ArticolBlog` | core/models/blog.py:7 | — |
| `BudgetCategory` | core/models/buget.py:14 | `event` → `Invitatie` (FK, CASCADE, `budget_categories`) |
| `BudgetItem` | core/models/buget.py:60 | `category` → `BudgetCategory` (FK, CASCADE, `items`)<br>`vendor_ref` → `Vendor` (FK, SET_NULL, `budget_items`) |
| `CerereStergere` | core/models/galerie.py:149 | `item_galerie` → `GalleryMedia` (FK, CASCADE, `cereri_stergere`) |
| `ChecklistTask` | core/models/checklist.py:8 | `invitation` → `Invitatie` (FK, CASCADE, `checklist_tasks`) |
| `ContactRequest` | core/models/suport.py:5 | — |
| `DarDigital` | core/models/dar_digital.py:8 | `invitation` → `Invitatie` (O2O, CASCADE, `dar_digital`) |
| `DaruriPrimite` | core/models/dar_digital.py:32 | `invitation` → `Invitatie` (FK, CASCADE, `daruri_primite`) |
| `EvenimentStripe` | core/models/plati.py:89 | — |
| `EventCollaborator` | core/models/colaboratori.py:8 | `invitation` → `Invitatie` (FK, CASCADE, `collaborators`)<br>`invited_by` → `User` (FK, SET_NULL, `sent_collab_invitations`)<br>`user` → `User` (FK, CASCADE, `collaborations`) |
| `GalleryAccessToken` | core/models/galerie.py:95 | `invitation` → `Invitatie` (FK, CASCADE, `gallery_access_tokens`) |
| `GalleryMedia` | core/models/galerie.py:24 | `access_token` → `GalleryAccessToken` (FK, SET_NULL, `media`)<br>`invitation` → `Invitatie` (FK, CASCADE, `gallery_media`)<br>`owner` → `User` (FK, CASCADE, `uploaded_gallery_media`) |
| `GrupInvitati` | core/models/invitati.py:8 | `invitatie` → `Invitatie` (FK, CASCADE, `grupuri`) |
| `GuestbookMessage` | core/models/galerie.py:132 | `invitation` → `Invitatie` (FK, CASCADE, `guestbook_messages`) |
| `HotelRecomandat` | core/models/transport.py:27 | `transport_info` → `TransportInfo` (FK, CASCADE, `hoteluri`) |
| `Invitatie` | core/models/invitatie.py:21 | `owner` → `User` (FK, CASCADE, `invitatii`) |
| `InvitatieView` | core/models/invitatie.py:225 | `invitatie` → `Invitatie` (FK, CASCADE, `views`) |
| `MelodieSugerate` | core/models/playlist.py:8 | `invitation` → `Invitatie` (FK, CASCADE, `melodii_sugerate`) |
| `MomentEveniment` | core/models/desfasurator.py:8 | `invitation` → `Invitatie` (FK, CASCADE, `momente`) |
| `Notificare` | core/models/notificari.py:9 | `invitation` → `Invitatie` (FK, CASCADE, `notificari`)<br>`user` → `User` (FK, CASCADE, `notificari`) |
| `OptiuneSondaj` | core/models/sondaje.py:29 | `sondaj` → `Sondaj` (FK, CASCADE, `optiuni`) |
| `PastrareGalerie` | core/models/galerie.py:79 | `invitatie` → `Invitatie` (O2O, CASCADE, `pastrare_galerie`) |
| `Plan` | core/models/plati.py:9 | — |
| `ProdusWishlist` | core/models/wishlist.py:8 | `invitation` → `Invitatie` (FK, CASCADE, `wishlist`) |
| `Profile` | core/models/cont.py:8 | `user` → `User` (O2O, CASCADE) |
| `Purchase` | core/models/plati.py:36 | `invitation` → `Invitatie` (FK, SET_NULL, `purchases`)<br>`plan` → `Plan` (FK, PROTECT, `purchases`)<br>`user` → `User` (FK, SET_NULL, `purchases`) |
| `RaspunsSondaj` | core/models/sondaje.py:38 | `optiune` → `OptiuneSondaj` (FK, CASCADE, `raspunsuri`)<br>`sondaj` → `Sondaj` (FK, CASCADE, `raspunsuri_sondaj`) |
| `Raspunsuri` | core/models/invitati.py:22 | `gallery_access_token` → `GalleryAccessToken` (FK, SET_NULL, `responses`)<br>`grupuri` → `GrupInvitati` (M2M, —, `membri`)<br>`invitatie` → `Invitatie` (FK, CASCADE, `raspunsuri`) |
| `SeatingPlan` | core/models/mese.py:8 | `actualizat_de` → `User` (FK, SET_NULL, `planuri_mese_actualizate`)<br>`invitatie` → `Invitatie` (O2O, CASCADE, `plan_mese`) |
| `Sondaj` | core/models/sondaje.py:8 | `invitation` → `Invitatie` (FK, CASCADE, `sondaje`) |
| `SupportArticle` | core/models/suport.py:48 | `category` → `SupportCategory` (FK, CASCADE, `articles`) |
| `SupportCategory` | core/models/suport.py:33 | — |
| `Templates` | core/models/sabloane.py:8 | — |
| `TransportInfo` | core/models/transport.py:8 | `invitation` → `Invitatie` (O2O, CASCADE, `transport_info`) |
| `Vendor` | core/models/buget.py:44 | `event` → `Invitatie` (FK, CASCADE, `vendors`) |
| `VotMelodie` | core/models/playlist.py:25 | `melodie` → `MelodieSugerate` (FK, CASCADE, `voturi`) |

<a id="sectiune-avertismente"></a>
## ⚠️ Avertismente

### Template-uri referite care nu există (0)

_nimic_

### Template-uri cu erori de sintaxă (0)

_nimic_

### Rute fără nume (0)

_nimic_

### View-uri fără rută (candidați de cod mort → CREIER.md) (2)

- `lipseste` — core/views/pachet_necesar.py:36
- `pachet_necesar` — core/views/pachet_necesar.py:19

### Template-uri nereferite (candidați de cod mort → CREIER.md) (0)

_nimic_

### Fișiere statice nereferite (candidați de cod mort → CREIER.md) (0)

_nimic_

### Fișiere peste limita de linii (40)

- core/templates/index.html — 1745 linii (limită 250)
- core/templates/utilizator/info_nunta.html — 1325 linii (limită 250)
- core/templates/utilizator/organizare_mese.html — 1229 linii (limită 250)
- core/templates/raspunsurile_mele.html — 932 linii (limită 250)
- core/templates/dashboard/budget/summary.html — 818 linii (limită 250)
- core/templates/utilizator/dashboard.html — 783 linii (limită 250)
- core/templates/utilizator/galerie_foto.html — 717 linii (limită 250)
- core/templates/utilizator/transport_editor.html — 677 linii (limită 250)
- core/templates/utilizator/colaboratori.html — 637 linii (limită 250)
- core/templates/catalog.html — 611 linii (limită 250)
- core/templates/utilizator/sondaje.html — 593 linii (limită 250)
- core/templates/utilizator/includes/sidebar.html — 580 linii (limită 250)
- core/templates/utilizator/wishlist.html — 575 linii (limită 250)
- core/templates/utilizator/checklist.html — 572 linii (limită 250)
- core/templates/utilizator/grupuri.html — 519 linii (limită 250)
- core/templates/utilizator/invitatie_hub.html — 515 linii (limită 250)
- core/templates/preturi.html — 496 linii (limită 250)
- core/templates/utilizator/dar_digital.html — 494 linii (limită 250)
- core/templates/utilizator/timeline.html — 487 linii (limită 250)
- core/templates/utilizator/invitatiile_mele.html — 475 linii (limită 250)
- core/templates/utilizator/base_dashboard.html — 466 linii (limită 250)
- core/templates/contact.html — 464 linii (limită 250)
- core/templates/utilizator/ecard_editor.html — 437 linii (limită 250)
- core/templates/utilizator/whatsapp.html — 424 linii (limită 250)
- core/templates/base.html — 422 linii (limită 250)
- core/templates/utilizator/cont_setari.html — 419 linii (limită 250)
- core/templates/suport/articol.html — 397 linii (limită 250)
- core/templates/utilizator/playlist.html — 350 linii (limită 250)
- core/templates/utilizator/plati.html — 348 linii (limită 250)
- core/templates/login.html — 315 linii (limită 250)
- core/templates/suport/index.html — 314 linii (limită 250)
- core/templates/register.html — 296 linii (limită 250)
- core/templates/legal/privacy.html — 286 linii (limită 250)
- core/templates/modele/belvedere_nocturn.html — 285 linii (limită 250)
- core/templates/legal/terms.html — 283 linii (limită 250)
- core/templates/utilizator/stats_dashboard.html — 272 linii (limită 250)
- core/templates/modele/velvet_ivory.html — 261 linii (limită 250)
- core/templates/utilizator/statistici_galerie.html — 259 linii (limită 250)
- core/templates/public/gallery_public.html — 256 linii (limită 250)
- core/templates/utilizator/statistici_invitatie.html — 255 linii (limită 250)

<a id="sectiune-note"></a>
## 📝 Note

_(scrise de mână — păstrate la regenerare)_

- **Fără pagină 404 proprie:** `404.html` nu există, dar e randat explicit în `invitations.py` și `gallery.py` → link greșit de invitație/galerie dă 500 (B37 în `CREIER.md`). Rutele inexistente primesc pagina 404 implicită Django.
- **Șabloane de invitație:** fișierul e ales din `Invitatie.sablon` / `Templates.template_url` (DB), randat ca `modele/<fișier>`. Cele 14 din `modele/` sunt **temporare** (decizie 2026-11-15): se înlocuiesc în S5 cu `templates/invitatii/_base/` + `templates/invitatii/<nume>/`. Nu investi în ele.
- **„Servicii”** = `core/services/<funcționalitate>.py` (logica de business: acces, pachete, rsvp, galerie, mese, buget, cont, parametri) + `notificari`, `emails`, `utils`. `core/views/_base.py` nu mai există (2026-11-15).
- **Funcțiile „(ascuns la lansare)”** nu sunt cod mort: se ascund cu feature flags (`core/features.py`, S1), codul rămâne.
