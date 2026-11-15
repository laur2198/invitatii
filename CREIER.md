# CREIER.md — memoria proiectului fioriuniti

> Citit la începutul fiecărei sesiuni Claude Code. Actualizat pe parcursul fiecărui task.
> Regulile de folosire sunt în `CLAUDE.md` → secțiunea „FIȘIERUL CREIER”.
> Gravitate: 🔴 blochează clienții · 🟡 important · 🟢 minor

Ultima actualizare: 2026-11-15 — audit inițial (smoke test pe toate cele 152 de rute, mod producție)

---

## 🔨 În lucru

_(task-ul curent, împărțit în pași; fiecare pas bifat imediat ce e verificat)_

- Task: —
  - [ ] …

---

## 🐞 Probleme deschise

| ID | Grav. | Unde | Problema | Plan |
|---|---|---|---|---|
| B01 | 🔴 | `requirements.txt` | Lipsesc `cryptography`, `reportlab`, `django-ratelimit`, `playwright` → aplicația nu pornește / pagini crapă pe instalare curată | S1 |
| B02 | 🔴 | `core/views/auth.py` (login) | `ModuleNotFoundError: django_ratelimit` la POST login → nimeni nu se poate loga | S1 |
| B03 | 🔴 | `core/views/auth.py` (register) | `login(request, user)` fără `backend` cu 2 backend-uri → 500 după crearea contului | S1 |
| B04 | 🔴 | `core/static/preview_templates_css/aurfiligranregal.css` | Referă `hero.jpg` inexistent → `collectstatic` eșuează → fără manifest, TOATE paginile dau 500 cu DEBUG=False | S1 |
| B05 | 🔴 | `core/templates/modele/adelina_alexandru.html` | `TemplateSyntaxError: default requires 2 arguments` → invitația crapă la invitați | S1 |
| B06 | 🔴 | `core/templates/modele/nunta_florala.html` | Ghilimele „” în argumentul `default:` → `TemplateSyntaxError` | S1 |
| B07 | 🔴 | `core/templates/modele/majorat_royal.html` | Idem B06 | S1 |
| B08 | 🔴 | `core/templates/modele/botez_lumina.html` | Expresie Python invalidă în template (`slice:"-1"|lower == "a" and "ă" or ""`) | S1 |
| B09 | 🔴 | Tabela `Templates` (id 3, `eden_modern.html`) | Fișierul template nu există → 500 | S1 |
| B10 | 🔴 | `core/views/account.py` `cont_export_date` | `FieldError: 'description'` pe ActivityLog → exportul GDPR crapă | S1 |
| B11 | 🔴 | `core/views/account.py` `cont_sterge` + `Purchase.user` (CASCADE) | `user.delete()` șterge definitiv invitațiile (soft-delete inutil) și **istoricul plăților** (obligație fiscală) | S1 |
| B12 | 🔴 | Paywall (`core/views/_base.py`) | Plata limitează doar nr. de evenimente; `max_guests`, `max_gallery_mb` nu sunt aplicate nicăieri → contul gratuit are tot | S7 |
| B13 | 🟡 | `core/views/invitations.py` export JPG/PDF | 500: `playwright` lipsă; și ar cere Chromium pe server | S1 (decizie) |
| B14 | 🟡 | `proiect/settings.py` | SQLite în producție, media pe disc local, email doar în consolă → fără reset parolă, fără notificări | S1–S2 |
| B15 | 🟡 | `core/fixtures/plans.json` | Prețuri 99/199/349 — diferite de prețurile oficiale (179/299/449 + 199) | S1 |
| B16 | 🟡 | `core/tests.py` | Doar 3 teste, 2 pică (manifest static în teste) | S1 |
| B17 | 🟡 | `proiect/settings.py` | Provider Apple activ fără chei (warning la fiecare pornire) | S1 |
| B18 | 🟡 | Înregistrare | 6 câmpuri (username, nume, prenume, email, parolă×2) — fricțiune mare | S4 |
| B19 | 🟡 | Rate limiting | Există doar la login; lipsește la înregistrare și resetare parolă | S2 |
| B20 | 🟡 | Login social | Fără unire de cont la același email; neverificat dacă userii sociali primesc `Profile`/onboarding | S2 |
| B21 | 🟢 | `Templates` | `aurfiligranregal.html` există ca fișier, dar nu e înregistrat în DB | S1 |
| B22 | 🟢 | Repo | Fișiere care nu au ce căuta în git: `*.dist-info/`, `bin/playwright.exe`, `typing_extensions.py`, `include/`, `media/` (deși e în `.gitignore`), `stitch/` (38 MB) | S1 |

**Neverificat încă** (necesită staging, S2): plată Stripe reală + webhook, upload galerie de la invitat cap-coadă (a dat 403 fără token de acces — de confirmat că e comportamentul corect), emailuri, login Google/Facebook, UX pe mobil.

---

## 💀 Cod mort

| ID | Ce | Dovadă | Stare |
|---|---|---|---|
| M01 | `setup_project.py` | Script de scaffolding inițial, nefolosit de aplicație | [ ] de șters |
| M02 | `code.html`, `screen.png` (rădăcină) | Mockup-uri exportate, nereferite | [ ] de șters |
| M03 | `typing_extensions.py`, `*.dist-info/`, `bin/`, `include/` | Pachete Python comise din greșeală | [ ] de șters |
| M04 | `core/templates/vizionare_invitatie.html` | Niciun `render`/`include`/`extends` găsit — **de confirmat** (verifică și referințe dinamice) | [ ] de verificat |
| M05 | `core/templates/editeaza_invitatie.html` | Idem | [ ] de verificat |
| M06 | `core/templates/utilizator/catalog_dashboard.html` | Idem | [ ] de verificat |
| M07 | `core/templates/utilizator/alege_sablon.html` | Idem | [ ] de verificat |
| M08 | `core/templates/utilizator/setari.html` | Idem | [ ] de verificat |

Notă: template-urile din `core/templates/modele/` sunt referite dinamic prin `Templates.template_url` din DB — **nu sunt cod mort**.

---

## 📏 Fișiere de spart (peste limită)

Python (S1): `core/models.py` 1216 · `core/views/gallery.py` 1123 · `core/views/budget.py` 674 · `core/views/_base.py` 667 · `core/views/invitations.py` 641 · `core/urls.py` (152 rute) · `proiect/settings.py` 295 (→ base/dev/prod)

Template-uri / CSS / JS (la redesign, S3–S8): `index.html` 1745 · `utilizator/info_nunta.html` 1325 · `utilizator/organizare_mese.html` 1219 · `styles_utilizator/base_dashboard.css` 1188 · `raspunsurile_mele.html` 932 · `public/gallery_public.js` 914 · `dashboard/budget/summary.html` 818 · `utilizator/dashboard.html` 783 · `utilizator/galerie_foto.html` 717 · `utilizator/colaboratori.html` 634 · `catalog.html` 611 · `utilizator/includes/sidebar.html` 564 · `utilizator/base_dashboard.html` 560 · `utilizator/checklist.html` 558 · `utilizator/grupuri.html` 519 · `styles_utilizator/raspunsurile_mele.css` 505
(funcțiile ascunse cu flag — transport, sondaje, wishlist — se sparg doar când sunt reactivate)

---

## ✅ Rezolvate

| ID | Data | Commit | Ce s-a făcut |
|---|---|---|---|
| — | — | — | — |

---

## 📌 Decizii luate (nu se rediscută fără motiv)

- 2026-11-15 — Poziționare: organizator de nuntă B2C. Lansare 26 ian 2027.
- 2026-11-15 — Reparăm codul existent, nu rescriem. Frontend: design system nou + redesign pe ~20–25 ecrane critice.
- 2026-11-15 — Django SSR + Alpine.js, fără SPA. Hosting: VPS Hetzner + Cloudflare în față. Media pe R2.
- 2026-11-15 — Prețuri: 179 / 299 / 449 lei + galerie 199 lei. Organizare gratuită, plată la publicare.
- 2026-11-15 — Aplicație nativă: după lansare. Înainte: PWA.
- 2026-11-15 — Dar digital scos la lansare (risc fiscal/legal). Apple login scos.
