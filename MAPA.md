# MAPA.md — harta proiectului fioriuniti

> **Generat automat** de `python manage.py genereaza_mapa`. Nu edita tabelele de mână:
> regenerează după orice schimbare de rute, view-uri, template-uri, modele sau statice.
> Doar secțiunea „📝 Note” de la final se scrie de mână și e păstrată la regenerare.
>
> Legendă rute: **View** = fișier:linia `def`/`class` (prin decoratori) · **Template-uri** =
> șiruri `.html`/`.txt` din codul view-ului (`{…}` = parte dinamică) · **Servicii** = funcții din
> `services/`, `views/_base`, `notificari`, `emails`, `utils` · **CSS/JS** = din template-ul
> paginii și ce include (fără layout-ul părinte, vezi secțiunea Template-uri).

## Cuprins

**Rute pe funcționalități**

- [Pagini publice și blog](#f-public) — 9 rute
- [Autentificare](#f-autentificare) — 7 rute
- [Cont](#f-cont) — 4 rute
- [Dashboard](#f-dashboard) — 2 rute
- [Notificări](#f-notificari) — 4 rute
- [Invitație, catalog și export](#f-invitatie) — 12 rute
- [RSVP, invitați și grupuri](#f-rsvp) — 9 rute
- [Galerie](#f-galerie) — 20 rute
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
- [Modele și relații](#sectiune-modele)
- [⚠️ Avertismente](#sectiune-avertismente)
- [📝 Note](#sectiune-note)

## Rute pe funcționalități

<a id="f-public"></a>
### Pagini publice și blog

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/` | `home` | core/views/public.py:50 | `index.html` | `GalleryMedia`<br>`Invitatie` | — | — | — |
| `/blog/` | `blog` | core/views/public.py:26 | `public/blog.html` | `ArticolBlog` | — | — | — |
| `/blog/<slug:slug>/` | `blog_articol` | core/views/public.py:40 | `public/blog_articol.html` | `ArticolBlog` | — | — | — |
| `/confidentialitate/` | `privacy` | core/views/public.py:63 | `legal/privacy.html` | — | — | — | — |
| `/contact/` | `contact` | core/views/public.py:67 | `contact.html` | — | — | — | — |
| `/contact/submit/` | `contact_submit` | core/views/public.py:72 | — | `ContactRequest` | — | — | — |
| `/despre/` | `despre` | core/views/public.py:22 | `public/despre.html` | — | — | — | — |
| `/galerie-foto/` | `galerie_landing` | core/views/public.py:17 | `public/galerie_landing.html` | `GalleryMedia` | — | — | — |
| `/termeni/` | `terms` | core/views/public.py:59 | `legal/terms.html` | — | — | — | — |

<a id="f-autentificare"></a>
### Autentificare

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/login/` | `login` | core/views/auth.py:39 | `login.html` | — | `AuthenticationForm` | — | — |
| `/logout/` | `logout` | pachet: `django.contrib.auth.views.LogoutView` | `registration/logged_out.html (implicit pachet)` | — | — | — | — |
| `/parola/resetare/` | `password_reset` | pachet: `django.contrib.auth.views.PasswordResetView` | `auth/password_reset.html`<br>`auth/password_reset_email.txt`<br>`auth/password_reset_subject.txt` | — | — | — | — |
| `/parola/resetare/<uidb64>/<token>/` | `password_reset_confirm` | pachet: `django.contrib.auth.views.PasswordResetConfirmView` | `auth/password_reset_confirm.html` | — | — | — | — |
| `/parola/resetare/gata/` | `password_reset_complete` | pachet: `django.contrib.auth.views.PasswordResetCompleteView` | `auth/password_reset_complete.html` | — | — | — | — |
| `/parola/resetare/trimis/` | `password_reset_done` | pachet: `django.contrib.auth.views.PasswordResetDoneView` | `auth/password_reset_done.html` | — | — | — | — |
| `/register/` | `register` | core/views/auth.py:14 | `register.html` | — | `SignupForm` | `notificari.notifica_bun_venit` | — |

<a id="f-cont"></a>
### Cont

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/cont/export-date/` | `cont_export_date` | core/views/account.py:90 | — | `ActivityLog`<br>`EventCollaborator`<br>`GalleryMedia`<br>`Invitatie`<br>`Purchase`<br>`Raspunsuri` | — | — | — |
| `/cont/onboarding/gata/` | `onboarding_done` | core/views/account.py:56 | — | `Profile` | — | — | — |
| `/cont/setari/` | `cont_setari` | core/views/account.py:21 | `utilizator/cont_setari.html` | `Profile` | `AccountPasswordChangeForm`<br>`ProfileInfoForm` | — | — |
| `/cont/sterge/` | `cont_sterge` | core/views/account.py:64 | `utilizator/cont_sterge.html` | `Invitatie` | — | — | — |

<a id="f-dashboard"></a>
### Dashboard

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/dashboard/` | `dashboard` | core/views/dashboard.py:45 | `utilizator/dashboard.html` | `InvitatieView`<br>`Raspunsuri` | — | `views._base._get_accessible_events`<br>`views._base._user_can_create_event` | — |
| `/dashboard/set-inv/` | `set_active_invitation` | core/views/dashboard.py:27 | — | — | — | `services.parametri.uuid_valid`<br>`views._base._get_accessible_events` | — |

<a id="f-notificari"></a>
### Notificări

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/notificari/` | `notificari` | core/views/notificari.py:39 | `utilizator/notificari.html` | `Notificare` | — | — | — |
| `/notificari/<int:pk>/citit/` | `notificare_citita` | core/views/notificari.py:64 | — | `Notificare` | — | — | — |
| `/notificari/api/` | `notificari_api` | core/views/notificari.py:13 | — | `Notificare` | — | — | — |
| `/notificari/toate-citite/` | `notificari_toate_citite` | core/views/notificari.py:72 | — | `Notificare` | — | — | — |

<a id="f-invitatie"></a>
### Invitație, catalog și export

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/catalog/` | `catalog` | core/views/invitations.py:36 | `catalog.html` | `Templates` | — | — | — |
| `/catalog/aplica/<str:sablon>/` | `sablon` | core/views/invitations.py:219 | — | `Templates` | — | `services.parametri.uuid_valid`<br>`views._base._get_accessible_events`<br>`views._base.user_has_perm` | — |
| `/catalog/model/<str:model>/` | `afisare_model` | core/views/invitations.py:195 | `modele/{…}` | `Templates` | — | — | — |
| `/inv/<str:slug_or_id>/` | `inv_publica` | core/views/invitations.py:459 | `404.html`<br>`modele/{…}`<br>`utilizator/inv_expirata.html`<br>`utilizator/inv_password.html` | `Invitatie`<br>`InvitatieView` | — | `notificari.notifica_prima_vizualizare`<br>`views._base._build_gallery_access_url`<br>`views._base._gallery_session_key`<br>`views._base._process_rsvp_submission` | — |
| `/invitatie/<uuid:pk>/export/jpg/` | `export_jpg` | core/views/exports.py:60 | — | — | — | — | — |
| `/invitatie/<uuid:pk>/export/pdf/` | `export_pdf` | core/views/exports.py:108 | — | — | — | — | — |
| `/invitatie/<uuid:pk>/hub/` | `invitatie_hub` | core/views/invitations.py:424 | `utilizator/invitatie_hub.html` | — | — | `views._base._get_accessible_events` | — |
| `/invitatie/autosave/` | `invitatie_autosave` | core/views/invitations.py:601 | — | — | — | `views._base._get_accessible_events`<br>`views._base.user_has_perm` | — |
| `/invitatie/creare/` | `creare_invitatie` | core/views/invitations.py:65 | `creare_invitatie.html` | `Invitatie` | `InvitatieForm` | `views._base._user_can_create_event` | — |
| `/invitatie/editare/` | `edit` | core/views/invitations.py:280 | `utilizator/info_nunta.html` | `Invitatie`<br>`Templates` | `InvitatieForm` | `services.parametri.uuid_valid`<br>`views._base._get_accessible_events`<br>`views._base.user_has_perm` | — |
| `/invitatie/lista/` | `invitatiile_mele` | core/views/invitations.py:358 | `utilizator/invitatiile_mele.html` | — | — | `views._base._get_accessible_events` | — |
| `/invitatie/sterge/<uuid:pk>/` | `sterge_invitatie` | core/views/invitations.py:97 | `sterge_invitatie.html` | `Invitatie` | `Form` | — | — |

<a id="f-rsvp"></a>
### RSVP, invitați și grupuri

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/grupuri/` | `grupuri_dashboard` | core/views/groups.py:16 | `utilizator/grupuri.html` | `GrupInvitati`<br>`Invitatie`<br>`Raspunsuri` | — | `views._base._get_accessible_events`<br>`views._base.user_can_access_event` | — |
| `/grupuri/<int:pk>/` | `grup_detail` | core/views/groups.py:77 | `utilizator/grup_detail.html` | `GrupInvitati` | — | `views._base.user_can_access_event` | — |
| `/inv/<str:slug_or_id>/confirmare/` | `rsvp_confirmare` | core/views/rsvp.py:47 | `rsvp_confirmare.html` | `Raspunsuri` | — | `views._base._process_rsvp_submission` | — |
| `/raspunsuri/` | `raspunsurile_mele` | core/views/rsvp.py:109 | `raspunsurile_mele.html` | `GrupInvitati`<br>`Invitatie`<br>`Raspunsuri` | — | `views._base._get_selected_event`<br>`views._base._parse_positive_int`<br>`views._base.user_can_access_event` | — |
| `/raspunsuri/<int:pk>/editeaza/` | `edit_raspuns` | core/views/rsvp.py:328 | — | `GrupInvitati`<br>`Raspunsuri` | — | `views._base._parse_positive_int`<br>`views._base.user_can_access_event` | — |
| `/raspunsuri/<int:pk>/prezent/` | `toggle_present` | core/views/rsvp.py:382 | — | `ActivityLog`<br>`Raspunsuri` | — | `views._base.user_can_access_event` | — |
| `/raspunsuri/<int:pk>/sterge/` | `delete_raspuns` | core/views/rsvp.py:311 | — | `ActivityLog`<br>`Raspunsuri` | — | `views._base.user_can_access_event` | — |
| `/raspunsuri/<int:raspuns_pk>/grup/<int:grup_pk>/` | `raspuns_toggle_grup` | core/views/groups.py:95 | — | `GrupInvitati`<br>`Raspunsuri` | — | `views._base.user_can_access_event` | — |
| `/whatsapp/` | `whatsapp_generator` | core/views/whatsapp.py:58 | `utilizator/whatsapp.html` | `GrupInvitati`<br>`Raspunsuri` | — | `services.parametri.uuid_valid`<br>`views._base._get_accessible_events` | — |

<a id="f-galerie"></a>
### Galerie

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/galerie-publica/<str:slug_or_id>/` | `galerie_publica` | core/views/gallery.py:116 | `404.html`<br>`public/gallery_public.html` | — | — | `views._base._build_gallery_access_url`<br>`views._base._gallery_session_key`<br>`views._base._get_gallery_media_page`<br>`views._base._resolve_invitation` | `public/gallery_public.css`<br>`public/gallery_public.js` |
| `/galerie-publica/<str:slug_or_id>/acces/` | `galerie_publica_access_api` | core/views/gallery.py:258 | — | `GalleryAccessToken` | — | `views._base._resolve_invitation` | — |
| `/galerie-publica/<str:slug_or_id>/auto-aprobare/` | `galerie_auto_aprobare` | core/views/gallery.py:615 | — | — | — | `views._base._resolve_invitation` | — |
| `/galerie-publica/<str:slug_or_id>/cerere-stergere/` | `galerie_cerere_stergere` | core/views/gallery.py:659 | — | `CerereStergere`<br>`GalleryMedia` | — | `views._base._resolve_invitation` | — |
| `/galerie-publica/<str:slug_or_id>/cerere-stergere/<int:cerere_pk>/` | `galerie_cerere_stergere_procesa` | core/views/gallery.py:696 | — | `CerereStergere` | — | `views._base._resolve_invitation` | — |
| `/galerie-publica/<str:slug_or_id>/cereri/` | `galerie_cereri_list` | core/views/gallery.py:738 | — | `CerereStergere` | — | `views._base._resolve_invitation` | — |
| `/galerie-publica/<str:slug_or_id>/download-zip/` | `galerie_download_zip_guest` | core/views/gallery.py:1040 | — | `GalleryAccessToken`<br>`GalleryMedia` | — | `views._base._resolve_invitation` | — |
| `/galerie-publica/<str:slug_or_id>/guestbook/` | `galerie_guestbook` | core/views/gallery.py:779 | — | `GuestbookMessage` | — | `views._base._resolve_invitation` | — |
| `/galerie-publica/<str:slug_or_id>/guestbook/<int:mesaj_pk>/` | `galerie_guestbook_modereaza` | core/views/gallery.py:834 | — | `GuestbookMessage` | — | `views._base._resolve_invitation` | — |
| `/galerie-publica/<str:slug_or_id>/media/` | `galerie_publica_media_api` | core/views/gallery.py:352 | — | — | — | `views._base._get_gallery_media_page`<br>`views._base._parse_positive_int`<br>`views._base._resolve_invitation` | — |
| `/galerie-publica/<str:slug_or_id>/mesaj/` | `galerie_publica_message_api` | core/views/gallery.py:232 | — | — | — | `views._base._resolve_invitation` | — |
| `/galerie-publica/<str:slug_or_id>/modereaza/` | `galerie_moderare` | core/views/gallery.py:571 | — | `ActivityLog`<br>`GalleryMedia` | — | `views._base._resolve_invitation` | — |
| `/galerie-publica/<str:slug_or_id>/pending/` | `galerie_pending` | core/views/gallery.py:637 | — | `GalleryMedia` | — | `views._base._resolve_invitation`<br>`views._base._serialize_gallery_media` | — |
| `/galerie-publica/<str:slug_or_id>/upload-guest/` | `galerie_publica_guest_upload` | core/views/gallery.py:460 | — | `GalleryAccessToken`<br>`GalleryMedia` | — | `notificari.notifica_foto_noua`<br>`views._base._compress_gallery_image`<br>`views._base._gallery_session_key`<br>`views._base._resolve_invitation`<br>`views._base._serialize_gallery_media` | — |
| `/galerie-publica/<str:slug_or_id>/upload/` | `galerie_publica_upload_api` | core/views/gallery.py:383 | — | `GalleryMedia` | — | `notificari.notifica_foto_noua`<br>`views._base._compress_gallery_image`<br>`views._base._resolve_invitation`<br>`views._base._serialize_gallery_media` | — |
| `/galerie/` | `galerie_foto` | core/views/gallery.py:65 | `utilizator/galerie_foto.html` | — | — | `views._base._gather_invitation_media`<br>`views._base._get_selected_event` | — |
| `/galerie/<uuid:pk>/download-zip/` | `galerie_download_zip` | core/views/gallery.py:996 | — | `GalleryMedia`<br>`Invitatie` | — | — | — |
| `/galerie/<uuid:pk>/guestbook/print/` | `galerie_guestbook_print` | core/views/gallery.py:1102 | `utilizator/guestbook_print.html` | `GuestbookMessage`<br>`Invitatie` | — | — | — |
| `/galerie/<uuid:pk>/qr/` | `galerie_qr` | core/views/gallery.py:870 | — | `Invitatie` | — | — | — |
| `/galerie/<uuid:pk>/statistici/` | `galerie_statistici` | core/views/gallery.py:913 | `utilizator/statistici_galerie.html` | `CerereStergere`<br>`GalleryMedia`<br>`GuestbookMessage`<br>`Invitatie` | — | — | — |

<a id="f-mese"></a>
### Plan de mese

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/mese/` | `organizare_mese` | core/views/seating.py:23 | `utilizator/organizare_mese.html` | `Raspunsuri`<br>`SeatingPlan` | — | `views._base._compute_seating_summary`<br>`views._base._get_accessible_events` | — |
| `/mese/api/` | `organizare_mese_api` | core/views/seating.py:152 | — | `Invitatie`<br>`SeatingPlan` | — | `services.parametri.uuid_valid`<br>`views._base._compute_seating_summary`<br>`views._base.user_can_access_event` | — |
| `/mese/pdf/` | `mese_export_pdf` | core/views/seating.py:194 | — | `SeatingPlan` | — | `services.parametri.uuid_valid`<br>`views._base._compute_seating_summary`<br>`views._base._get_accessible_events` | — |

<a id="f-buget"></a>
### Buget

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/buget/` | `budget_summary` | core/views/budget.py:51 | `dashboard/budget/summary.html` | `BudgetCategory`<br>`BudgetItem`<br>`Raspunsuri` | `BudgetCurrencyForm` | `views._base._get_selected_event`<br>`views._base._resolve_currency_code`<br>`views._base.user_has_perm` | — |
| `/buget/categorie/<int:category_id>/` | `budget_category_detail` | core/views/budget.py:177 | `dashboard/budget/category_detail.html` | `BudgetCategory` | — | `views._base._get_accessible_events`<br>`views._base._resolve_currency_code`<br>`views._base.user_has_perm` | — |
| `/buget/categorie/<int:category_id>/editare/` | `budget_category_edit` | core/views/budget.py:384 | `dashboard/budget/category_form.html` | `BudgetCategory` | `BudgetCategoryForm` | `views._base._get_accessible_events`<br>`views._base._resolve_currency_code`<br>`views._base.user_has_perm` | — |
| `/buget/categorie/<int:category_id>/export/` | `budget_export_category` | core/views/budget.py:513 | — | `BudgetCategory` | — | `views._base._resolve_currency_code`<br>`views._base.user_has_perm` | — |
| `/buget/categorie/<int:category_id>/jos/` | `budget_category_move_down` | core/views/budget.py:460 | — | `BudgetCategory` | — | `views._base.user_has_perm` | — |
| `/buget/categorie/<int:category_id>/sterge/` | `budget_category_delete` | core/views/budget.py:415 | `dashboard/budget/category_confirm_delete.html` | `BudgetCategory` | — | `views._base._get_accessible_events`<br>`views._base.user_has_perm` | — |
| `/buget/categorie/<int:category_id>/sus/` | `budget_category_move_up` | core/views/budget.py:444 | — | `BudgetCategory` | — | `views._base.user_has_perm` | — |
| `/buget/categorie/noua/` | `budget_category_create` | core/views/budget.py:339 | `dashboard/budget/category_form.html` | `BudgetCategory` | `BudgetCategoryForm` | `views._base._get_selected_event`<br>`views._base._resolve_currency_code`<br>`views._base.user_has_perm` | — |
| `/buget/export/` | `budget_export_summary` | core/views/budget.py:476 | — | `BudgetItem` | — | `views._base._get_selected_event`<br>`views._base._resolve_currency_code`<br>`views._base.user_has_perm` | — |
| `/buget/export/pdf/` | `budget_export_pdf` | core/views/budget.py:547 | — | `BudgetCategory`<br>`BudgetItem` | — | `views._base._get_selected_event`<br>`views._base._resolve_currency_code`<br>`views._base.user_has_perm` | — |
| `/buget/item/<int:item_id>/editare/` | `budget_item_edit` | core/views/budget.py:273 | `dashboard/budget/item_form.html` | `BudgetItem` | `BudgetItemForm` | `views._base._get_accessible_events`<br>`views._base.user_has_perm` | — |
| `/buget/item/<int:item_id>/sterge/` | `budget_item_delete` | core/views/budget.py:309 | `dashboard/budget/confirm_delete.html` | `BudgetItem` | — | `views._base._get_accessible_events`<br>`views._base.user_has_perm` | — |
| `/buget/item/nou/<int:category_id>/` | `budget_item_create` | core/views/budget.py:238 | `dashboard/budget/item_form.html` | `BudgetCategory` | `BudgetItemForm` | `views._base._get_accessible_events`<br>`views._base.user_has_perm` | — |

<a id="f-checklist"></a>
### Checklist

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/checklist/` | `checklist` | core/views/checklist.py:40 | `utilizator/checklist.html` | `ChecklistTask` | — | `views._base._get_selected_event` | — |
| `/checklist/api/` | `checklist_task_create` | core/views/checklist.py:82 | — | `ChecklistTask` | — | — | — |
| `/checklist/api/<int:task_id>/` | `checklist_task_edit` | core/views/checklist.py:114 | — | `ActivityLog`<br>`ChecklistTask` | — | `views._base._get_accessible_events` | — |
| `/checklist/reorder/` | `checklist_reorder` | core/views/checklist.py:194 | — | `ChecklistTask` | — | — | — |
| `/checklist/suggestii/` | `checklist_suggestions` | core/views/checklist.py:157 | — | `ChecklistTask` | — | — | — |

<a id="f-desfasurator"></a>
### Desfășurător

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/inv/<str:slug_or_id>/timeline/` | `timeline_public` | core/views/timeline.py:226 | `utilizator/timeline_public.html` | `Invitatie`<br>`MomentEveniment` | — | — | — |
| `/timeline/` | `timeline` | core/views/timeline.py:18 | `utilizator/timeline.html` | `MomentEveniment` | — | `views._base._get_selected_event` | — |
| `/timeline/api/` | `timeline_moment_create` | core/views/timeline.py:47 | — | `MomentEveniment` | — | — | — |
| `/timeline/api/<int:moment_id>/` | `timeline_moment_edit` | core/views/timeline.py:77 | — | `MomentEveniment` | — | `views._base._get_accessible_events` | — |
| `/timeline/pdf/` | `timeline_export_pdf` | core/views/timeline.py:120 | — | `MomentEveniment` | — | `views._base._get_selected_event` | — |

<a id="f-colaboratori"></a>
### Colaboratori

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/colaboratori/` | `colaboratori` | core/views/collaborators.py:29 | `utilizator/colaboratori.html` | `EventCollaborator` | — | `views._base._get_selected_event`<br>`views._base.user_has_perm` | — |
| `/colaboratori/<int:collab_id>/perms/` | `colaborator_perms` | core/views/collaborators.py:183 | — | `EventCollaborator` | — | `views._base.user_has_perm` | — |
| `/colaboratori/<int:collab_id>/rol/` | `colaborator_schimba_rol` | core/views/collaborators.py:137 | — | `EventCollaborator` | — | `views._base.user_has_perm` | — |
| `/colaboratori/<int:collab_id>/sterge/` | `colaborator_sterge` | core/views/collaborators.py:161 | — | `ActivityLog`<br>`EventCollaborator` | — | `views._base.user_has_perm` | — |
| `/colaboratori/accepta/<str:token>/` | `colaborator_accepta` | core/views/collaborators.py:330 | — | `EventCollaborator` | — | `notificari.notifica_colaborator_acceptat` | — |
| `/colaboratori/activitate/` | `activitate_log` | core/views/collaborators.py:211 | `utilizator/activitate.html` | `ActivityLog` | — | `views._base._get_selected_event` | — |
| `/colaboratori/invita/` | `colaborator_invita` | core/views/collaborators.py:70 | — | `ActivityLog`<br>`EventCollaborator` | — | `emails.send_collaborator_invite`<br>`services.parametri.uuid_valid`<br>`views._base._get_accessible_events`<br>`views._base.user_has_perm` | — |

<a id="f-statistici"></a>
### Statistici invitație

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/invitatie/<uuid:pk>/statistici/` | `invitatie_statistici` | core/views/statistics.py:20 | `utilizator/statistici_invitatie.html` | `Invitatie`<br>`InvitatieView` | — | `views._base._get_accessible_events` | `styles_utilizator/statistici_invitatie.css` |

<a id="f-raport"></a>
### Raport post-eveniment

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/raport/` | `raport_eveniment` | core/views/raport.py:28 | `utilizator/raport_eveniment.html` | `BudgetCategory`<br>`ChecklistTask`<br>`GalleryMedia`<br>`GuestbookMessage`<br>`InvitatieView`<br>`MelodieSugerate`<br>`MomentEveniment`<br>`ProdusWishlist`<br>`Raspunsuri` | — | `views._base._get_selected_event` | — |

<a id="f-plati"></a>
### Plăți

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/cont/plati/` | `plati` | core/views/billing.py:182 | `utilizator/plati.html` | `Purchase` | — | — | — |
| `/cont/plati/<int:purchase_id>/factura/` | `factura_download` | core/views/billing.py:208 | `plata/factura.html` | `Purchase` | — | — | — |
| `/cont/plati/<int:purchase_id>/retrimite-bon/` | `plati_retrimite_bon` | core/views/billing.py:192 | — | `Purchase` | — | `notificari.notifica_plata_confirmata` | — |
| `/preturi/` | `preturi` | core/views/billing.py:27 | `preturi.html` | `Plan` | — | — | — |
| `/stripe/cancel/` | `stripe_cancel` | core/views/billing.py:137 | `plata/cancel.html` | — | — | — | — |
| `/stripe/checkout/` | `stripe_create_checkout` | core/views/billing.py:37 | — | `Invitatie`<br>`Plan`<br>`Purchase` | — | — | — |
| `/stripe/success/` | `stripe_success` | core/views/billing.py:106 | `plata/success.html` | `Purchase` | — | `notificari.notifica_plata_confirmata` | — |
| `/stripe/webhook/` | `stripe_webhook` | core/views/billing.py:143 | — | `Purchase` | — | `notificari.notifica_plata_confirmata` | — |

<a id="f-suport"></a>
### Suport

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/suport/` | `suport` | core/views/support.py:12 | `suport/index.html` | `SupportArticle`<br>`SupportCategory` | — | — | — |
| `/suport/<slug:slug>/` | `suport_articol` | core/views/support.py:64 | `suport/articol.html` | `SupportArticle` | — | — | — |
| `/suport/<slug:slug>/rating/` | `suport_articol_rating` | core/views/support.py:34 | — | `SupportArticle` | — | — | — |

<a id="f-admin-intern"></a>
### Admin intern

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/fioriuniti-admin/` | `saas_admin` | core/views/admin_saas.py:17 | `admin_saas/dashboard.html` | `Invitatie`<br>`Plan`<br>`Purchase`<br>`Raspunsuri` | — | — | — |

<a id="f-playlist"></a>
### Playlist (ascuns la lansare)

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/inv/<str:slug_or_id>/playlist/` | `playlist_public` | core/views/playlist.py:27 | — | `MelodieSugerate`<br>`VotMelodie` | — | — | — |
| `/inv/<str:slug_or_id>/playlist/<int:melodie_id>/vot/` | `playlist_vot` | core/views/playlist.py:66 | — | `MelodieSugerate`<br>`VotMelodie` | — | — | — |
| `/inv/<str:slug_or_id>/playlist/sugestie/` | `playlist_sugestie` | core/views/playlist.py:42 | — | `MelodieSugerate` | — | — | — |
| `/playlist/` | `playlist_dashboard` | core/views/playlist.py:91 | `utilizator/playlist.html` | `MelodieSugerate` | — | `views._base._get_selected_event` | — |
| `/playlist/<int:melodie_id>/sterge/` | `playlist_sterge` | core/views/playlist.py:108 | — | `MelodieSugerate` | — | `views._base._get_accessible_events` | — |
| `/playlist/export/csv/` | `playlist_export_csv` | core/views/playlist.py:118 | — | `MelodieSugerate` | — | `views._base._get_selected_event` | — |
| `/playlist/export/pdf/` | `playlist_export_pdf` | core/views/playlist.py:136 | — | `MelodieSugerate` | — | `views._base._get_selected_event` | — |

<a id="f-sondaje"></a>
### Sondaje (ascuns la lansare)

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/inv/<str:slug_or_id>/sondaje/` | `sondaj_public` | core/views/surveys.py:101 | — | `RaspunsSondaj`<br>`Sondaj` | — | — | — |
| `/inv/<str:slug_or_id>/sondaje/<int:sondaj_id>/raspunde/` | `sondaj_raspunde` | core/views/surveys.py:125 | — | `OptiuneSondaj`<br>`RaspunsSondaj`<br>`Sondaj` | — | — | — |
| `/sondaje/` | `sondaje_dashboard` | core/views/surveys.py:40 | `utilizator/sondaje.html` | `Sondaj` | — | `views._base._get_selected_event` | — |
| `/sondaje/api/` | `sondaj_create` | core/views/surveys.py:56 | — | `OptiuneSondaj`<br>`Sondaj` | — | — | — |
| `/sondaje/api/<int:sondaj_id>/` | `sondaj_edit` | core/views/surveys.py:78 | — | `Sondaj` | — | `views._base._get_accessible_events` | — |
| `/sondaje/export/csv/` | `sondaje_export_csv` | core/views/surveys.py:168 | — | `RaspunsSondaj`<br>`Sondaj` | — | `views._base._get_selected_event` | — |
| `/sondaje/export/pdf/` | `sondaje_export_pdf` | core/views/surveys.py:200 | — | `RaspunsSondaj`<br>`Sondaj` | — | `views._base._get_selected_event` | — |

<a id="f-ecard"></a>
### eCard (ascuns la lansare)

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/ecard/` | `ecard_editor` | core/views/ecard.py:16 | `utilizator/ecard_editor.html` | `GalleryMedia` | — | `views._base._get_selected_event` | — |
| `/ecard/api/` | `ecard_save` | core/views/ecard.py:35 | — | — | — | `views._base._get_selected_event` | — |
| `/ecard/broadcast/` | `ecard_broadcast` | core/views/ecard.py:56 | — | — | — | `emails.send_ecard_broadcast`<br>`views._base._get_selected_event` | — |
| `/inv/<str:slug_or_id>/ecard/` | `ecard_public` | core/views/ecard.py:70 | `utilizator/ecard_public.html` | `Invitatie` | — | — | — |

<a id="f-dar-digital"></a>
### Dar digital (ascuns la lansare)

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/dar-digital/` | `dar_digital_dashboard` | core/views/dar_digital.py:36 | `utilizator/dar_digital.html` | `DarDigital`<br>`DaruriPrimite` | — | `views._base._get_selected_event` | — |
| `/dar-digital/config/` | `dar_digital_config` | core/views/dar_digital.py:57 | — | `DarDigital` | — | `views._base._get_selected_event` | — |
| `/dar-digital/webhook/` | `dar_digital_webhook` | core/views/dar_digital.py:184 | — | `DaruriPrimite` | — | — | — |
| `/inv/<str:slug_or_id>/dar/` | `dar_digital_public` | core/views/dar_digital.py:82 | `public/dar_digital_public.html` | `DarDigital` | — | — | — |
| `/inv/<str:slug_or_id>/dar/intent/` | `dar_digital_intent` | core/views/dar_digital.py:100 | — | `DarDigital`<br>`DaruriPrimite` | — | — | — |

<a id="f-wishlist"></a>
### Wishlist (ascuns la lansare)

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/inv/<str:slug_or_id>/wishlist/` | `wishlist_public` | core/views/wishlist.py:108 | — | `ProdusWishlist` | — | — | — |
| `/inv/<str:slug_or_id>/wishlist/<int:produs_id>/rezerva/` | `wishlist_rezerva` | core/views/wishlist.py:115 | — | `ProdusWishlist` | — | — | — |
| `/wishlist/` | `wishlist_dashboard` | core/views/wishlist.py:38 | `utilizator/wishlist.html` | `ProdusWishlist` | — | `views._base._get_selected_event` | — |
| `/wishlist/api/` | `wishlist_produs_create` | core/views/wishlist.py:56 | — | `ProdusWishlist` | — | — | — |
| `/wishlist/api/<int:produs_id>/` | `wishlist_produs_edit` | core/views/wishlist.py:79 | — | `ProdusWishlist` | — | `views._base._get_accessible_events` | — |
| `/wishlist/fetch-url/` | `wishlist_fetch_url` | core/views/wishlist.py:139 | — | — | — | — | — |

<a id="f-transport"></a>
### Transport și cazare (ascuns la lansare)

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/inv/<str:slug_or_id>/transport/` | `transport_public` | core/views/transport.py:101 | `public/transport_public.html` | `Invitatie` | — | — | — |
| `/transport/` | `transport_editor` | core/views/transport.py:26 | `utilizator/transport_editor.html` | `TransportInfo` | — | `views._base._get_selected_event` | — |
| `/transport/api/` | `transport_save` | core/views/transport.py:43 | — | `TransportInfo` | — | — | — |
| `/transport/hotel/` | `hotel_create` | core/views/transport.py:63 | — | `HotelRecomandat`<br>`TransportInfo` | — | — | — |
| `/transport/hotel/<int:hotel_id>/` | `hotel_edit` | core/views/transport.py:90 | — | `HotelRecomandat` | — | `views._base._get_accessible_events` | — |

<a id="f-etichete"></a>
### Etichete (ascuns la lansare)

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/etichete/` | `etichete_preview` | core/views/etichete.py:58 | `utilizator/etichete.html` | — | — | `views._base._get_selected_event` | — |
| `/etichete/pdf/` | `etichete_pdf` | core/views/etichete.py:73 | — | — | — | `views._base._get_selected_event` | — |

<a id="f-statistici-extinse"></a>
### Statistici extinse (ascuns la lansare)

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/stats/` | `stats_dashboard` | core/views/stats_full.py:25 | `utilizator/stats_dashboard.html` | `BudgetCategory`<br>`ChecklistTask`<br>`GalleryMedia`<br>`GrupInvitati`<br>`InvitatieView`<br>`Raspunsuri` | — | `views._base._get_selected_event` | — |

<a id="f-seo"></a>
### SEO (sitemap, robots)

| URL | Nume | View | Template-uri | Modele | Formulare | Servicii | CSS/JS |
|---|---|---|---|---|---|---|---|
| `/robots.txt` | ⚠️ fără nume | pachet: `django.views.generic.base.TemplateView` | `robots.txt` | — | — | — | — |
| `/sitemap.xml` | `django.contrib.sitemaps.views.sitemap` | pachet: `django.contrib.sitemaps.views.sitemap` | — | — | — | — | — |

<a id="f-social"></a>
### Login social (django-allauth)

32 rute din pachet extern, sub `/social/`. Nu sunt detaliate (nu e codul nostru).

<a id="sectiune-sabloane"></a>
## Template-uri

`modele/*.html` = **ales dinamic** din `Templates.template_url` (DB), nu dintr-o rută fixă.

| Template | Linii | Extends | Include | CSS/JS | Note |
|---|---|---|---|---|---|
| `admin_saas/dashboard.html` | 113 | `base.html` | — | — | — |
| `auth/password_reset.html` | 143 | `base.html` | — | — | — |
| `auth/password_reset_complete.html` | 36 | `base.html` | — | — | — |
| `auth/password_reset_confirm.html` | 104 | `base.html` | — | — | — |
| `auth/password_reset_done.html` | 40 | `base.html` | — | — | — |
| `auth/password_reset_email.txt` | 13 | — | — | — | — |
| `auth/password_reset_subject.txt` | 1 | — | — | — | — |
| `base.html` | 419 | — | — | `scripts/site.js` | ⚠️ peste 250 linii |
| `catalog.html` | 611 | `base.html` | — | — | ⚠️ peste 250 linii |
| `contact.html` | 447 | `base.html` | — | — | ⚠️ peste 250 linii |
| `creare_invitatie.html` | 10 | `utilizator/info_nunta.html` | — | — | — |
| `dashboard/budget/category_confirm_delete.html` | 87 | `utilizator/base_dashboard.html` | — | — | — |
| `dashboard/budget/category_detail.html` | 243 | `utilizator/base_dashboard.html` | — | — | — |
| `dashboard/budget/category_form.html` | 117 | `utilizator/base_dashboard.html` | — | — | — |
| `dashboard/budget/confirm_delete.html` | 85 | `utilizator/base_dashboard.html` | — | — | — |
| `dashboard/budget/item_form.html` | 178 | `utilizator/base_dashboard.html` | — | — | — |
| `dashboard/budget/summary.html` | 818 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `editeaza_invitatie.html` | 13 | `base.html` | — | — | ⚠️ nereferit |
| `emails/account_deleted.html` | 10 | `emails/base_email.html` | — | — | — |
| `emails/base_email.html` | 36 | — | — | — | — |
| `emails/collaborator_invite.html` | 10 | `emails/base_email.html` | — | — | — |
| `emails/dar_receipt.html` | 29 | `emails/base_email.html` | — | — | — |
| `emails/ecard_broadcast.html` | 26 | `emails/base_email.html` | — | — | — |
| `emails/first_view_notification.html` | 17 | `emails/base_email.html` | — | — | — |
| `emails/gallery_upload.html` | 8 | `emails/base_email.html` | — | — | — |
| `emails/payment_receipt.html` | 30 | `emails/base_email.html` | — | — | — |
| `emails/raport_post_eveniment.html` | 75 | `emails/base_email.html` | — | — | — |
| `emails/rsvp_notification.html` | 32 | `emails/base_email.html` | — | — | — |
| `emails/welcome.html` | 15 | `emails/base_email.html` | — | — | — |
| `footermodele.html` | 50 | — | — | `preview_templates_css/footer_preview.css` | — |
| `index.html` | 1745 | `base.html` | — | — | ⚠️ peste 250 linii |
| `legal/privacy.html` | 283 | `base.html` | — | — | ⚠️ peste 250 linii |
| `legal/terms.html` | 280 | `base.html` | — | — | ⚠️ peste 250 linii |
| `login.html` | 315 | `base.html` | — | — | ⚠️ peste 250 linii |
| `modele/_public_head.html` | 14 | — | — | — | — |
| `modele/_public_nav.html` | 127 | — | — | `public/public_shell.css` | — |
| `modele/adelina_alexandru.html` | 265 | — | `footermodele.html`<br>`modele/_public_head.html`<br>`modele/_public_nav.html`<br>`modele/partials/gallery_strip.html`<br>`modele/partials/rsvp_form.html` | `preview_templates_css/adelina_alexandru.css`<br>`scripts/preview.js` | ales dinamic (DB)<br>⚠️ peste 250 linii |
| `modele/aniversare_bloom.html` | 184 | — | `modele/_public_head.html`<br>`modele/_public_nav.html`<br>`modele/partials/gallery_strip.html`<br>`modele/partials/rsvp_form.html` | `preview_templates_css/aniversare_bloom.css` | ales dinamic (DB) |
| `modele/aniversare_garden.html` | 197 | — | `modele/_public_head.html`<br>`modele/_public_nav.html`<br>`modele/partials/gallery_strip.html`<br>`modele/partials/rsvp_form.html` | `preview_templates_css/aniversare_garden.css` | ales dinamic (DB) |
| `modele/aniversare_noir.html` | 169 | — | `modele/_public_head.html`<br>`modele/_public_nav.html`<br>`modele/partials/gallery_strip.html`<br>`modele/partials/rsvp_form.html` | `preview_templates_css/aniversare_noir.css` | ales dinamic (DB) |
| `modele/aurfiligranregal.html` | 258 | — | `footermodele.html`<br>`modele/_public_head.html`<br>`modele/_public_nav.html`<br>`modele/partials/gallery_strip.html`<br>`modele/partials/rsvp_form.html` | `preview_templates_css/aurfiligranregal.css` | ales dinamic (DB)<br>⚠️ peste 250 linii<br>⚠️ eroare de sintaxă |
| `modele/belvedere_nocturn.html` | 293 | — | `footermodele.html`<br>`modele/_public_head.html`<br>`modele/_public_nav.html`<br>`modele/partials/gallery_strip.html`<br>`modele/partials/rsvp_form.html` | `preview_templates_css/belvedere_nocturn.css`<br>`scripts/preview.js` | ales dinamic (DB)<br>⚠️ peste 250 linii |
| `modele/botez_lumina.html` | 165 | — | `modele/_public_head.html`<br>`modele/_public_nav.html`<br>`modele/partials/gallery_strip.html`<br>`modele/partials/rsvp_form.html` | `preview_templates_css/botez_lumina.css` | ales dinamic (DB) |
| `modele/botez_nour.html` | 163 | — | `modele/_public_head.html`<br>`modele/_public_nav.html`<br>`modele/partials/gallery_strip.html`<br>`modele/partials/rsvp_form.html` | `preview_templates_css/botez_nour.css` | ales dinamic (DB) |
| `modele/botez_pearl.html` | 164 | — | `modele/_public_head.html`<br>`modele/_public_nav.html`<br>`modele/partials/gallery_strip.html`<br>`modele/partials/rsvp_form.html` | `preview_templates_css/botez_pearl.css` | ales dinamic (DB) |
| `modele/celestial_midnight.html` | 215 | — | `modele/_public_head.html`<br>`modele/_public_nav.html`<br>`modele/partials/gallery_strip.html`<br>`modele/partials/rsvp_form.html` | `preview_templates_css/celestial_midnight.css` | ales dinamic (DB) |
| `modele/editorial_noir.html` | 204 | — | `modele/_public_head.html`<br>`modele/_public_nav.html`<br>`modele/partials/gallery_strip.html`<br>`modele/partials/rsvp_form.html` | `preview_templates_css/editorial_noir.css` | ales dinamic (DB) |
| `modele/majorat_elegance.html` | 153 | — | `modele/_public_head.html`<br>`modele/_public_nav.html`<br>`modele/partials/gallery_strip.html`<br>`modele/partials/rsvp_form.html` | `preview_templates_css/majorat_elegance.css` | ales dinamic (DB) |
| `modele/majorat_neon.html` | 146 | — | `modele/_public_head.html`<br>`modele/_public_nav.html`<br>`modele/partials/gallery_strip.html`<br>`modele/partials/rsvp_form.html` | `preview_templates_css/majorat_neon.css` | ales dinamic (DB) |
| `modele/majorat_royal.html` | 147 | — | `modele/_public_head.html`<br>`modele/_public_nav.html`<br>`modele/partials/gallery_strip.html`<br>`modele/partials/rsvp_form.html` | `preview_templates_css/majorat_royal.css` | ales dinamic (DB) |
| `modele/nunta_florala.html` | 223 | — | `modele/_public_head.html`<br>`modele/_public_nav.html`<br>`modele/partials/gallery_strip.html`<br>`modele/partials/rsvp_form.html` | `preview_templates_css/nunta_florala.css` | ales dinamic (DB) |
| `modele/nunta_minimalist.html` | 200 | — | `modele/_public_head.html`<br>`modele/_public_nav.html`<br>`modele/partials/gallery_strip.html`<br>`modele/partials/rsvp_form.html` | `preview_templates_css/nunta_minimalist.css` | ales dinamic (DB) |
| `modele/partials/gallery_strip.html` | 32 | — | — | — | — |
| `modele/partials/rsvp_form.html` | 231 | — | — | — | — |
| `modele/riviera_blush.html` | 206 | — | `modele/_public_head.html`<br>`modele/_public_nav.html`<br>`modele/partials/gallery_strip.html`<br>`modele/partials/rsvp_form.html` | `preview_templates_css/riviera_blush.css` | ales dinamic (DB) |
| `modele/sage_botanical.html` | 240 | — | `modele/_public_head.html`<br>`modele/_public_nav.html`<br>`modele/partials/gallery_strip.html`<br>`modele/partials/rsvp_form.html` | `preview_templates_css/sage_botanical.css` | ales dinamic (DB) |
| `modele/velvet_ivory.html` | 261 | — | `modele/_public_head.html`<br>`modele/_public_nav.html`<br>`modele/partials/gallery_strip.html`<br>`modele/partials/rsvp_form.html` | `preview_templates_css/velvet_ivory.css` | ales dinamic (DB)<br>⚠️ peste 250 linii |
| `plata/cancel.html` | 113 | `base.html` | — | — | — |
| `plata/factura.html` | 85 | — | — | — | — |
| `plata/success.html` | 132 | `base.html` | — | — | — |
| `preturi.html` | 481 | `base.html` | — | — | ⚠️ peste 250 linii |
| `public/blog.html` | 162 | `base.html` | — | — | — |
| `public/blog_articol.html` | 128 | `base.html` | — | — | — |
| `public/dar_digital_public.html` | 188 | — | — | — | — |
| `public/despre.html` | 138 | `base.html` | — | — | — |
| `public/galerie_landing.html` | 178 | `base.html` | — | — | — |
| `public/gallery_public.html` | 247 | — | — | `public/gallery_public.css`<br>`public/gallery_public.js` | — |
| `public/transport_public.html` | 103 | — | — | — | — |
| `raspunsurile_mele.html` | 932 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `register.html` | 324 | `base.html` | — | — | ⚠️ peste 250 linii |
| `robots.txt` | 30 | — | — | — | — |
| `rsvp_confirmare.html` | 185 | — | — | — | — |
| `sterge_invitatie.html` | 125 | `base.html` | — | — | — |
| `suport/articol.html` | 397 | `base.html` | — | — | ⚠️ peste 250 linii |
| `suport/index.html` | 314 | `base.html` | — | — | ⚠️ peste 250 linii |
| `utilizator/activitate.html` | 123 | `utilizator/base_dashboard.html` | — | — | — |
| `utilizator/alege_sablon.html` | 85 | `utilizator/base_dashboard.html` | — | — | ⚠️ nereferit |
| `utilizator/base_dashboard.html` | 560 | — | `utilizator/includes/sidebar.html` | `styles_utilizator/base_dashboard.css` | ⚠️ peste 250 linii |
| `utilizator/catalog_dashboard.html` | 183 | `utilizator/base_dashboard.html` | — | — | ⚠️ nereferit |
| `utilizator/checklist.html` | 558 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `utilizator/colaboratori.html` | 634 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `utilizator/cont_setari.html` | 416 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `utilizator/cont_sterge.html` | 186 | `utilizator/base_dashboard.html` | — | — | — |
| `utilizator/dar_digital.html` | 490 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `utilizator/dashboard.html` | 783 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `utilizator/ecard_editor.html` | 429 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `utilizator/ecard_public.html` | 93 | — | — | — | — |
| `utilizator/etichete.html` | 80 | `utilizator/base_dashboard.html` | — | — | — |
| `utilizator/galerie_foto.html` | 717 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `utilizator/grup_detail.html` | 227 | `utilizator/base_dashboard.html` | — | — | — |
| `utilizator/grupuri.html` | 519 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `utilizator/guestbook_print.html` | 213 | — | — | — | — |
| `utilizator/includes/sidebar.html` | 564 | — | — | — | ⚠️ peste 250 linii |
| `utilizator/info_nunta.html` | 1325 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `utilizator/inv_expirata.html` | 119 | — | — | — | — |
| `utilizator/inv_password.html` | 197 | — | — | — | — |
| `utilizator/invitatie_hub.html` | 480 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `utilizator/invitatiile_mele.html` | 475 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `utilizator/notificari.html` | 81 | `utilizator/base_dashboard.html` | — | — | — |
| `utilizator/organizare_mese.html` | 1219 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `utilizator/plati.html` | 348 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `utilizator/playlist.html` | 345 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `utilizator/raport_eveniment.html` | 191 | `utilizator/base_dashboard.html` | — | — | — |
| `utilizator/setari.html` | 301 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii<br>⚠️ nereferit |
| `utilizator/sondaje.html` | 584 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `utilizator/statistici_galerie.html` | 253 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `utilizator/statistici_invitatie.html` | 255 | `utilizator/base_dashboard.html` | — | `styles_utilizator/statistici_invitatie.css` | ⚠️ peste 250 linii |
| `utilizator/stats_dashboard.html` | 272 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `utilizator/timeline.html` | 481 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `utilizator/timeline_public.html` | 78 | — | — | — | — |
| `utilizator/transport_editor.html` | 664 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `utilizator/whatsapp.html` | 424 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `utilizator/wishlist.html` | 567 | `utilizator/base_dashboard.html` | — | — | ⚠️ peste 250 linii |
| `vizionare_invitatie.html` | 72 | `utilizator/base_dashboard.html` | — | — | ⚠️ nereferit |

<a id="sectiune-modele"></a>
## Modele și relații

| Model | Definit în | Relații (câmp → țintă, tip, on_delete, related_name) |
|---|---|---|
| `ActivityLog` | core/models.py:1015 | `invitation` → `Invitatie` (FK, CASCADE, `activity_logs`)<br>`user` → `User` (FK, SET_NULL, `activity_logs`) |
| `ArticolBlog` | core/models.py:1132 | — |
| `BudgetCategory` | core/models.py:491 | `event` → `Invitatie` (FK, CASCADE, `budget_categories`) |
| `BudgetItem` | core/models.py:662 | `category` → `BudgetCategory` (FK, CASCADE, `items`)<br>`vendor_ref` → `Vendor` (FK, SET_NULL, `budget_items`) |
| `CerereStergere` | core/models.py:351 | `item_galerie` → `GalleryMedia` (FK, CASCADE, `cereri_stergere`) |
| `ChecklistTask` | core/models.py:849 | `invitation` → `Invitatie` (FK, CASCADE, `checklist_tasks`) |
| `ContactRequest` | core/models.py:271 | — |
| `DarDigital` | core/models.py:1069 | `invitation` → `Invitatie` (O2O, CASCADE, `dar_digital`) |
| `DaruriPrimite` | core/models.py:1093 | `invitation` → `Invitatie` (FK, CASCADE, `daruri_primite`) |
| `EventCollaborator` | core/models.py:537 | `invitation` → `Invitatie` (FK, CASCADE, `collaborators`)<br>`invited_by` → `User` (FK, SET_NULL, `sent_collab_invitations`)<br>`user` → `User` (FK, CASCADE, `collaborations`) |
| `GalleryAccessToken` | core/models.py:297 | `invitation` → `Invitatie` (FK, CASCADE, `gallery_access_tokens`) |
| `GalleryMedia` | core/models.py:240 | `invitation` → `Invitatie` (FK, CASCADE, `gallery_media`)<br>`owner` → `User` (FK, CASCADE, `uploaded_gallery_media`) |
| `GrupInvitati` | core/models.py:410 | `invitatie` → `Invitatie` (FK, CASCADE, `grupuri`) |
| `GuestbookMessage` | core/models.py:334 | `invitation` → `Invitatie` (FK, CASCADE, `guestbook_messages`) |
| `HotelRecomandat` | core/models.py:996 | `transport_info` → `TransportInfo` (FK, CASCADE, `hoteluri`) |
| `Invitatie` | core/models.py:22 | `owner` → `User` (FK, CASCADE, `invitatii`) |
| `InvitatieView` | core/models.py:826 | `invitatie` → `Invitatie` (FK, CASCADE, `views`) |
| `MelodieSugerate` | core/models.py:887 | `invitation` → `Invitatie` (FK, CASCADE, `melodii_sugerate`) |
| `MomentEveniment` | core/models.py:869 | `invitation` → `Invitatie` (FK, CASCADE, `momente`) |
| `Notificare` | core/models.py:1173 | `invitation` → `Invitatie` (FK, CASCADE, `notificari`)<br>`user` → `User` (FK, CASCADE, `notificari`) |
| `OptiuneSondaj` | core/models.py:937 | `sondaj` → `Sondaj` (FK, CASCADE, `optiuni`) |
| `Plan` | core/models.py:720 | — |
| `ProdusWishlist` | core/models.py:957 | `invitation` → `Invitatie` (FK, CASCADE, `wishlist`) |
| `Profile` | core/models.py:390 | `user` → `User` (O2O, CASCADE) |
| `Purchase` | core/models.py:746 | `invitation` → `Invitatie` (FK, SET_NULL, `purchases`)<br>`plan` → `Plan` (FK, PROTECT, `purchases`)<br>`user` → `User` (FK, CASCADE, `purchases`) |
| `RaspunsSondaj` | core/models.py:946 | `optiune` → `OptiuneSondaj` (FK, CASCADE, `raspunsuri`)<br>`sondaj` → `Sondaj` (FK, CASCADE, `raspunsuri_sondaj`) |
| `Raspunsuri` | core/models.py:424 | `gallery_access_token` → `GalleryAccessToken` (FK, SET_NULL, `responses`)<br>`grupuri` → `GrupInvitati` (M2M, —, `membri`)<br>`invitatie` → `Invitatie` (FK, CASCADE, `raspunsuri`) |
| `SeatingPlan` | core/models.py:470 | `invitatie` → `Invitatie` (FK, CASCADE, `seating_plans`)<br>`owner` → `User` (FK, CASCADE, `seating_plans`) |
| `Sondaj` | core/models.py:916 | `invitation` → `Invitatie` (FK, CASCADE, `sondaje`) |
| `SupportArticle` | core/models.py:805 | `category` → `SupportCategory` (FK, CASCADE, `articles`) |
| `SupportCategory` | core/models.py:790 | — |
| `Templates` | core/models.py:197 | — |
| `TransportInfo` | core/models.py:977 | `invitation` → `Invitatie` (O2O, CASCADE, `transport_info`) |
| `Vendor` | core/models.py:521 | `event` → `Invitatie` (FK, CASCADE, `vendors`) |
| `VotMelodie` | core/models.py:904 | `melodie` → `MelodieSugerate` (FK, CASCADE, `voturi`) |

<a id="sectiune-avertismente"></a>
## ⚠️ Avertismente

### Template-uri referite care nu există (1)

- `404.html` — referit din core/views/gallery.py:119, core/views/invitations.py:474

### Template-uri cu erori de sintaxă (1)

- `modele/aurfiligranregal.html` — Could not parse the remainder: '”rsvp-form”' from '”rsvp-form”'

### Rute fără nume (1)

- `/robots.txt` — pachet: `django.views.generic.base.TemplateView`

### View-uri fără rută (candidați de cod mort → CREIER.md) (0)

_nimic_

### Template-uri nereferite (candidați de cod mort → CREIER.md) (5)

- `editeaza_invitatie.html`
- `utilizator/alege_sablon.html`
- `utilizator/catalog_dashboard.html`
- `utilizator/setari.html`
- `vizionare_invitatie.html`

### Fișiere statice nereferite (candidați de cod mort → CREIER.md) (13)

- `core/static/login.css`
- `core/static/register.css`
- `core/static/scripts/app.js`
- `core/static/styles_utilizator/alege_sablon.css`
- `core/static/styles_utilizator/budget.css`
- `core/static/styles_utilizator/dashboard.css`
- `core/static/styles_utilizator/galerie_foto.css`
- `core/static/styles_utilizator/grupuri.css`
- `core/static/styles_utilizator/info_nunta.css`
- `core/static/styles_utilizator/invitatiile_mele.css`
- `core/static/styles_utilizator/organizare_mese.css`
- `core/static/styles_utilizator/raspunsurile_mele.css`
- `core/static/styles_utilizator/whatsapp.css`

### Fișiere peste limita de linii (52)

- core/templates/index.html — 1745 linii (limită 250)
- core/templates/utilizator/info_nunta.html — 1325 linii (limită 250)
- core/templates/utilizator/organizare_mese.html — 1219 linii (limită 250)
- core/models.py — 1216 linii (limită 300)
- core/views/gallery.py — 1123 linii (limită 300)
- core/templates/raspunsurile_mele.html — 932 linii (limită 250)
- core/templates/dashboard/budget/summary.html — 818 linii (limită 250)
- core/templates/utilizator/dashboard.html — 783 linii (limită 250)
- core/templates/utilizator/galerie_foto.html — 717 linii (limită 250)
- core/views/budget.py — 674 linii (limită 300)
- core/views/_base.py — 670 linii (limită 300)
- core/templates/utilizator/transport_editor.html — 664 linii (limită 250)
- core/views/invitations.py — 645 linii (limită 300)
- core/templates/utilizator/colaboratori.html — 634 linii (limită 250)
- core/templates/catalog.html — 611 linii (limită 250)
- core/templates/utilizator/sondaje.html — 584 linii (limită 250)
- core/templates/utilizator/wishlist.html — 567 linii (limită 250)
- core/templates/utilizator/includes/sidebar.html — 564 linii (limită 250)
- core/templates/utilizator/base_dashboard.html — 560 linii (limită 250)
- core/templates/utilizator/checklist.html — 558 linii (limită 250)
- core/templates/utilizator/grupuri.html — 519 linii (limită 250)
- core/templates/utilizator/dar_digital.html — 490 linii (limită 250)
- core/templates/preturi.html — 481 linii (limită 250)
- core/templates/utilizator/timeline.html — 481 linii (limită 250)
- core/templates/utilizator/invitatie_hub.html — 480 linii (limită 250)
- core/templates/utilizator/invitatiile_mele.html — 475 linii (limită 250)
- core/templates/contact.html — 447 linii (limită 250)
- core/templates/utilizator/ecard_editor.html — 429 linii (limită 250)
- core/templates/utilizator/whatsapp.html — 424 linii (limită 250)
- core/templates/base.html — 419 linii (limită 250)
- core/templates/utilizator/cont_setari.html — 416 linii (limită 250)
- core/forms.py — 401 linii (limită 300)
- core/views/rsvp.py — 398 linii (limită 300)
- core/templates/suport/articol.html — 397 linii (limită 250)
- core/views/collaborators.py — 362 linii (limită 300)
- core/templates/utilizator/plati.html — 348 linii (limită 250)
- core/templates/utilizator/playlist.html — 345 linii (limită 250)
- core/templates/register.html — 324 linii (limită 250)
- core/views/seating.py — 319 linii (limită 300)
- core/templates/login.html — 315 linii (limită 250)
- core/templates/suport/index.html — 314 linii (limită 250)
- proiect/settings.py — 304 linii (limită 300)
- core/templates/utilizator/setari.html — 301 linii (limită 250)
- core/templates/modele/belvedere_nocturn.html — 293 linii (limită 250)
- core/templates/legal/privacy.html — 283 linii (limită 250)
- core/templates/legal/terms.html — 280 linii (limită 250)
- core/templates/utilizator/stats_dashboard.html — 272 linii (limită 250)
- core/templates/modele/adelina_alexandru.html — 265 linii (limită 250)
- core/templates/modele/velvet_ivory.html — 261 linii (limită 250)
- core/templates/modele/aurfiligranregal.html — 258 linii (limită 250)
- core/templates/utilizator/statistici_invitatie.html — 255 linii (limită 250)
- core/templates/utilizator/statistici_galerie.html — 253 linii (limită 250)

<a id="sectiune-note"></a>
## 📝 Note

_(scrise de mână — păstrate la regenerare)_

- **Fără pagină 404 proprie:** `404.html` nu există, dar e randat explicit în `invitations.py` și `gallery.py` → link greșit de invitație/galerie dă 500 (B37 în `CREIER.md`). Rutele inexistente primesc pagina 404 implicită Django.
- **Șabloane de invitație:** fișierul e ales din `Invitatie.sablon` / `Templates.template_url` (DB), randat ca `modele/<fișier>`. Lista din DB vine din migrațiile de date (0012–0014, 0026, 0041, 0042); `aurfiligranregal.html` există ca fișier, dar nu e în DB (B21).
- **„Servicii”** înseamnă azi mai ales `core/views/_base.py`; la spargerea lui (S1) helper-ele se mută în `core/services/<funcționalitate>.py`, iar coloana se actualizează singură.
- **Funcțiile „(ascuns la lansare)”** nu sunt cod mort: se ascund cu feature flags (`core/features.py`, S1), codul rămâne.
