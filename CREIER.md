# CREIER.md — memoria proiectului fioriuniti

> Citit la începutul fiecărei sesiuni Claude Code. Actualizat pe parcursul fiecărui task.
> Regulile de folosire sunt în `CLAUDE.md` → secțiunea „FIȘIERUL CREIER”.
> Gravitate: 🔴 blochează clienții · 🟡 important · 🟢 minor

Ultima actualizare: 2026-11-16 — galerie corectată la 50 GB (restul în S8). S4/S7 backend pornit pe `s4-s7-backend` (înregistrare cu email, onboarding, publicare, paywall B12). Anterior: S2 cod complet (PR #2), S1 unit în main (PR #1)

---

## 🔨 În lucru

_(task-ul curent, împărțit în pași; fiecare pas bifat imediat ce e verificat)_

- Task: **S7 + S8 — backend fără design** · branch `s7-s8-backend` (din `main` = 49ab9ca, după PR #4)
  - [x] 0. Documente: pașii, deciziile (upgrade, add-on doar pe Esențial, păstrarea galeriei), CLAUDE.md
  - [x] 1. `creeaza_cont_demo` (DEBUG=True): cont confirmat, invitație publicată cu Premium, 30 de RSVP, buget, checklist, plan de mese, poze
  - [x] 1b. Cod mort: `creeaza_cont_test` (înlocuit de demo) — M18
  - [x] 2. B86 — un plan de mese pe invitație (migrații 0061–0063, versiune anti-suprascriere), teste de izolare; pe drum B91
  - [x] 3. Stripe: upgrade cu diferența (credit = tot ce s-a plătit), add-on Galerie doar pentru Esențial, „Upgrade la Premium” pentru Complet, webhook idempotent
  - [x] 4. Emailul de după nuntă pe Celery beat (1–2 zile după, o singură dată, oferta potrivită pachetului)
  - [x] 6. PWA: manifest, iconițe, service worker doar pentru `/static/`
  - [x] 5. Galerie S8 backend: original + variantă web, video 500 MB, upload direct în R2, validare după conținut (B56), păstrare 12 luni cu remindere și perioadă de grație
    - [x] 5a. Original + variantă web (fără EXIF), stări, validare după conținut (B56), HEIC (`pillow-heif`) (a75e639)
    - [x] 5a'. Cod mort: `_compress_gallery_image` (înlocuit de procesare) — M19 (02f299a)
    - [x] 5b. Upload direct în R2 (URL semnat / multipart), confirmare, curățenie zilnică, teste pe S3 local (moto) + Chromium (9a078f4)
    - [x] 5c. Păstrare 12 luni: remindere, marcare, grație 7 zile, limită pe rulare + Sentry (4295fdf)
    - [x] 5d. CORS + lifecycle în `deploy/CE_FACE_LAURENTIU.md` (§4.5) + verificările pe staging (§15) (b1ed1c9)
    - [x] 5e. B92 — intrarea în galerie prin codul QR (cod pe invitație, nume → token în cookie, regenerare, oprirea încărcărilor, cod mascat în loguri/Sentry) _(acest commit)_

- Task: **S4 + S7 — backend fără design** · branch `s4-s7-backend` (din `s2-infra` = 0018989; PR #2 încă neunit pe GitHub la pornire, 2026-11-16)
  - [x] 0. Documente: B76–B78, B56/B72 → S8, B74 → S9, decizii, tabelul de prețuri din CLAUDE.md (9851244)
  - [x] 1. B75 — `STATICFILES_DIRS` scos (e6ea0a1)
  - [x] 2. B18 + B78 (+ B79 găsit pe drum) — înregistrare și login doar cu email; username aleator; termeni acceptați; email unic (3b567a3)
  - [x] 3. Onboarding (prenume miri, data exactă sau lună+an estimate, oraș, nr. invitați) → creează invitația (`Invitatie.data_estimata`, 0056) (d27abe4)
  - [x] 4. B77 — checklist pe luni generat automat (`services/checklist.py`, lista în `services/checklist_sarcini.py`, 35 de sarcini aprobate cu corecturile pentru Starea Civilă și biserică), recalculat la data exactă; `ChecklistTask.detalii` (0059) (e71e8c4)
  - [x] 5. B46 — redirect în onboarding (clasic, social, plasă de siguranță); `next` sigur are prioritate (21132fd; turul vechi șters: M17, c9d279c)
  - [x] 6. Starea „publicată” (`publicata_la`, 0057): public 404 pentru nepublicate, preview pentru owner/colaboratori; pe drum B80, B81 (1f345d7)
  - [x] 7. B12 + B29 + B76 — `services/pachete.py`: drepturi per invitație, aplicate în view-uri; checkout legat de invitație; testul de publicare activ (`Templates.premium`, 0058); pe drum B82; găsite B83–B86 (ef33b88); B85 (24ca9e2); B87 găsit în Chromium (c1b23e5)

- Task: **S2 — infrastructură, doar cod** ✅ (cod complet; infrastructura: `deploy/CE_FACE_LAURENTIU.md`) · branch `s2-infra` (din `s1-fundatie` = 77d2221; PR #1 încă nemergiat pe GitHub la 2026-11-16)
  - [x] 1. B24 proxy SSL (`SECURE_PROXY_SSL_HEADER`) + test fără buclă de redirect
  - [x] 2. Redis: cache în prod, setări Celery
  - [x] 3. Rate limit pe IP-ul real (X-Real-IP de la nginx) — B19, B25, B33; login IP+user + global IP; RSVP invitație+IP; înregistrare; contact; resetare parolă
  - [x] 4. Sentry (`send_default_pii=False`, environment)
  - [x] 5. R2: zona PUBLICĂ (poze invitație, OG, `media.fioriuniti.ro`) + zona PRIVATĂ (galerie, chitanțe, avatare; URL semnat 1h)
  - [x] 6. Emailuri: Brevo; păstrate welcome, RSVP organizator, confirmare plată, raport post-eveniment (S7); șterse gallery_upload, first_view; linkuri absolute
  - [x] 7. Celery + beat (send_raport_emails, clearsessions), emailuri prin task-uri
  - [x] 8. Verificare email (checkout acum, publicare în S7 — test pregătit); B20 Google auto, Facebook manual; Profile + onboarding social
  - [x] 9. Turnstile (înregistrare, resetare parolă, contact, RSVP, upload invitat)
  - [x] 10. B40 CSP report-only cu nonce + endpoint de raportare
  - [x] 11. `/healthz/` (DB, Redis, storage)
  - [x] 12. Staging: `noindex` global + Basic Auth
  - [x] 13. `deploy/` (VPS, SSH doar cu cheie, fail2ban, ufw doar Cloudflare, nginx real_ip, systemd, deploy.sh, backup age → R2 14 zile, restaurare)
  - [x] 14. `deploy/CE_FACE_LAURENTIU.md`
  - [x] 15. (opțional) MAPA: apelurile `modul.functie` în coloana Servicii

  **Predare (sesiunea s-a închis aici, 2026-11-16):**
  - **Oprit la:** S2 cod complet, totul commit-uit și împins; arbore curat. Ultimul pas făcut: B75 notat în CREIER.
    PR #2 (`s2-infra → main`) e **draft, doar pentru CI — NU se unește** fără aprobarea explicită a lui Laurențiu.
  - **PR #1 e unit** în `main` (merge commit `470ffac`), deci hash-urile S1 din CREIER există în `main`.
    `s2-infra` pornește din `77d2221` (= capul `s1-fundatie`) → PR #2 arată doar commit-urile S2, fără rebase.
  - **Urmează (nu e cod, e la Laurențiu):** `deploy/CE_FACE_LAURENTIU.md` pașii 1–15 (conturi, chei, DNS, server,
    testul de restaurare OBLIGATORIU, lista de verificare pe staging). Pentru cod: S3 din plan, după decizia de
    design; deschise din S2 → B72 (galerie vs. 100 MB Cloudflare, S6), B74 (text ștergere cont pentru Meta), B75.
  - **Context care nu se vede din cod:**
    - Containerul de lucru NU ajunge la `challenges.cloudflare.com` (politica de rețea): testul Turnstile pe
      endpoint-ul real rulează doar în CI (`TURNSTILE_RETEA=1`); local e sărit.
    - Testele cu Redis real rulează doar cu `REDIS_URL` setat (CI are serviciu Redis; local: `redis-server`).
    - În teste, `RATELIMIT_ENABLE=False` din runner; testele de limitare îl pornesc și îngheață ceasul
      `django_ratelimit.core.time.time` (ferestre fixe → altfel instabile).
    - `staticfiles/` rămas local face să treacă teste care pică în CI (collectstatic rulează DUPĂ teste în CI):
      șterge-l înainte de verificare.
    - CSP report-only: Chrome raportează un handler inline abia la declanșarea evenimentului → auditul S10 se
      face cu clickuri. 12 șabloane au încă handler-e inline.
    - Funcții Celery: emailurile pleacă prin `core.tasks.programeaza` (după commit); `send_ecard_broadcast`
      rămâne sincron (funcție ascunsă la lansare).
    - Generatorul MAPA a fost modificat de 2 ori în faza 2 (defecte): referințe la template-uri doar din contexte
      de randare + cod viu; apeluri `modul.functie`. Limită cunoscută rămasă: helper-ele locale din view-uri
      (ex. `_adauga` din `views/rsvp/raspunsuri.py`) nu propagă serviciile lor în coloana Servicii.

- Task: **S1 — calitate (Q1–Q11)** · branch `s1-fundatie` (după PR #1)
  - [x] Q1. Șterge `core/utils.py` (logică de acces veche) — cod mort
  - [x] Q8/Q9. `.env.example` compatibil decouple; prod forțează SMTP; `test_setari` independent de `.env`
  - [x] Q11. CI GitHub Actions (ruff, check, makemigrations, teste pe Postgres, collectstatic)
  - [x] Q10. ruff în `pyproject.toml`; `--fix` doar importuri (commit separat)
  - [x] Q6/Q7. URL-urile importă direct din modulele de view; `views/__init__.py` gol; view-uri redenumite
  - [x] Q5. `test_acces_izolare.py` — fiecare rută cu id/pk/uuid, user B pe obiectele lui A
  - [x] Q2. `except Exception`/`pass` restrânse sau logate
  - [x] Q3/Q4a. Teste + complexitate < C: upload invitat B(8) (aa47b77), contact A(4) (1eaa083), galerie publică D(27)→A(2) (1a5802e), RSVP D(27)→B(6) (77bf6b3); pe drum B58 + B59 (dcb6196)
  - [x] Q3b. Acoperire: toate modulele din services ≥80%, views/galerie, views/rsvp, plăți ≥70% (teste: servicii galerie, API galerie, RSVP organizator, plăți); pe drum B60–B67
  - [x] Q10b. `ruff check .` curat: 51 → 0 (a47ad4c)

- Task: **S1 — Bug-uri care blochează clienții (B01–B11, B13 + B23, B34, B32, B16)** · branch `s1-fundatie`
  - [x] 1. Branch `s1-fundatie` + commit `CLAUDE.md`, `CREIER.md`, plan (bb3a109)
  - [x] 2. Mediu curat (venv nou, doar `requirements.txt`) → B01 reprodus: aplicația nu pornește (`cryptography` lipsă)
  - [x] 3. Teste scrise și rulate (`core/tests/test_smoke.py`, `test_templates.py`, `test_auth.py`) → pică pe B01–B10 + B23 (nou)
  - [x] 4. B01 — `requirements.txt` complet (c3b2942)
  - [x] 5. B02 — login (`django_ratelimit`) — rezolvat de același commit (c3b2942), cod neschimbat; 6 teste de login trec
  - [x] 6. B03 — înregistrare (`login()` cu `backend`) (eca310f)
  - [x] 7. B04 — `collectstatic` (`hero.jpg`) (0c39a00) → a scos la iveală B35
  - [x] 8. B23 — `STORAGES["default"]` (e4c6a56); smoke complet cu toate pozele: nicio eroare nouă → raport trimis; OK primit
  - [x] 8a. `genereaza_mapa` (comandă + `core/services/mapa/` + `test_mapa.py`) + primul `MAPA.md`; secțiunea MAPA în `CLAUDE.md`
  - [x] 9. B05–B08 — 02dfc51, f114f3c, 938857c, 27446a4 — sintaxă în 4 șabloane
  - [x] 10. B09 — d2cbada (migrația 0048) — `eden_modern.html` lipsă
  - [x] 11. B10 — 8d73ffe — export GDPR (`description` → `detail`)
  - [x] 12. B34 — 1b35fd5 (30 de rute, nu 2) — `?inv=` invalid → 500
  - [x] 13. B16 — e928289 — setări de test (`SECURE_SSL_REDIRECT=False`, statice fără manifest)
  - [x] 14. B32 — fa51da2 — credențiale din `creeaza_cont_test.py` în variabile de mediu (fără rescriere de istorie)
  - [x] 8b. B35 — `og-image.png` nou + placeholder (3c69504); test `test_static_refs.py` (5060777)
  - [x] 8c. Decizie S5: 5 șabloane stricate scoase din DB (0049, fefd17d) + fișierele lor și `aurfiligranregal` șterse (d7b1c76); plan + decizie actualizate
  - [x] 14a. Cod mort: M04–M09 (d8b80b4), M11 (f70dcda)
  - [x] 15a. Branch de audit `claude/review-production-plan-oamuK`: cherry-pick (fără 5ae564a, fără partea `aurfiligranregal` din d32bd1b) + teste + verificare JS headless → B37 · 11 commit-uri (8192279…4858b7c); 12 pagini fără erori JS, checklist + desfășurător testate prin click
  - [x] 15b. B39 — `creeaza_cont_test` refuză cu DEBUG=False (d14f042)
  - [x] 15c. B13 — varianta B: feature flag `export_invitatie` OFF (butoane ascunse, rute 404) (2e2f2a1); M13 șters (d3d23e0)
  - [x] 15. B11 — anonimizare cont (aprobat) (529a8f6): + sesiuni închise, SocialAccount/EmailAddress șterse, scos din colaborări, email de confirmare
  - [x] 17. Curățenie repo: M03 (f775d34), M01–M02 (9af1e46), media/stitch/.vscode scoase din git (5972779)
  - [x] 18. Settings pe medii `proiect/settings/{base,dev,prod}.py` (5e6d6c7)
  - [x] 19. B17 Apple (916101e), B15 prețuri (f9a183a)
  - [x] 20. Feature flags pentru funcțiile ascunse la lansare (64717bf)
  - [x] 21. Spargerea fișierelor Python mari: models (939296a), urls (32b12ae), forms (86379c3), gallery → views/galerie/ (6fe2c0a), budget → views/buget/ (4b57368), invitations → views/invitatie/ (1ee763f); tests (03cc972)
  - [x] 22. `_base.py` → `core/services/`: mese 6b283c5, buget d413dfa, pachete 91f9c76, acces 1a126f5, galerie d76c198 (+ galerie_acces 1f757cb), rsvp 6880085; `_base.py` șters (e8208cf, M10 + M15)
  - [x] 23a. Spargere `rsvp.py` (4a0c7a4), `collaborators.py` (5163dcb), `seating.py` (794ad36)
  - [x] 23b. Caracterizare (buget ac78556, pagina publică 58b53ab) → servicii: buget (93f8d1f; 123→37 și 128→14 linii), pagina publică (16a0ab5; 119→30); B45 reparat pe drum
  - [x] 23c. Test RSVP public cap-coadă (8b631aa) → a găsit și reparat B48
  - [x] 23d. MAPA faza 1 → „MAPA: GATA” (7e153ae)
  - [x] 23e. PR `s1-fundatie` → `main`: https://github.com/laur2198/invitatii/pull/1 (fără merge, review la Laurențiu)
  - [x] 16. B13 — decizie: varianta B (flag), vezi 15c
---

## 🐞 Probleme deschise

| ID | Grav. | Unde | Problema | Plan |
|---|---|---|---|---|
| B26 | 🟡 | `core/views/billing.py:206-233` | `factura_download` folosește `xhtml2pdf` (nu e în `requirements.txt`) → în tăcere descarcă HTML în loc de PDF. Nici nu e factură fiscală validă | S9 (task în plan, la facturare) |
| B27 | 🟡 | `core/views/invitations.py:486-494` | Parole de invitație vechi în clar: `is_password_usable()` întoarce True și pentru text simplu → `check_password` pică mereu → invitații nu pot deschide invitația. De verificat dacă există date vechi în prod | S1–S5 |
| B28 | 🟡 | `core/views/invitations.py:612-639` | Autosave pe `link_personalizat` fără validare de format/unicitate → `IntegrityError` (constrângerea `uniq_nonempty_link_global`) → ~~500 cu textul excepției în JSON~~ (din 2026-11-16: 400 cu mesaj generic + log; rămâne validarea de format/unicitate a slug-ului) | S5 |
| B30 | 🟢 | `core/views/invitations.py:438` | `confirmare__isnull=True` pe câmp non-null → „în așteptare” e mereu 0 în hub | S5 |
| B31 | 🟢 | `core/views/invitations.py:217-249` | `sablon_viewer` schimbă șablonul invitației pe GET (modificare de date fără POST/CSRF) | S5 |
| B38 | 🟢 | `core/views/whatsapp.py:61,82` | `?grup=` care nu e număr → `ValueError` în `filter(grupuri__pk=...)` → 500 (doar pentru userul logat, pe pagina lui) | S1–S8 |
| B41 | 🟡 | `core/templates/modele/belvedere_nocturn.html:60-179` | Poze stock hardcodate (`/media/pexels-….jpg`, `Group 59.png`) în locul pozelor cuplului, cu alt-uri „Portret mireasă”, „Nașa” etc. → un cuplu care alege șablonul vede oameni străini. După B22 fișierele nu mai sunt în repo → pe un server nou imaginile lipsesc. Șablon temporar: se înlocuiește în S5 (decizie: nu investim în el) | S5 |
| B42 | 🟡 | `core/templates/index.html:1380-1430` | Landing-ul are prețuri hardcodate, învechite: Gratuit / „Premium 99 lei” / „Business 199 lei”, cu promisiuni inexistente („API acces”, „Branding propriu”, „Galerie 20 GB”) → contrazic prețurile oficiale (risc protecția consumatorului). Se rezolvă la landing-ul nou | S3 (staging protejat + noindex în S2) |
| B43 | 🟢 | `core/services/buget.py` `CATEGORII_IMPLICITE` | Categoriile implicite ale bugetului sunt în engleză („Reception”, „Apparel”…) — contrar regulii de limbă. Traducere = schimbare de comportament (testele de caracterizare se actualizează) | S8 (redesign buget) |
| B44 | 🟢 | `core/services/buget_pdf.py` (și celelalte PDF-uri reportlab) | Helvetica nu are diacritice românești → „ș/ț/ă/î/â” din numele cuplului și categorii ies greșit în PDF. Necesită un font TTF înregistrat | S8 |
| B47 | 🟢 | `core/views/invitatie/publica.py` | După parola corectă, același POST trece și prin RSVP → pagina deblocată arată erori („Alege dacă poți veni”). Fixat în caracterizare | S5 (RSVP refăcut) |
| B53 | 🟡 | `core/views/wishlist.py` `wishlist_fetch_url_api` | SSRF: serverul descarcă orice URL `http(s)` primit de la user (inclusiv adrese interne: `http://127.0.0.1`, `169.254.169.254`). Funcție ascunsă la lansare (flag OFF) — de rezolvat înainte de reactivare (allowlist de domenii sau blocarea IP-urilor private) | După lansare |
| B97 | 🟡 | `core/models/invitatie.py:212` `soft_delete` | O invitație ștearsă de organizator primește doar `deleted_at`; datele ei (RSVP-uri cu nume și telefoane, bonuri din buget, poze) rămân pentru totdeauna — nu există nicio curățare ulterioară. Galeria e acoperită acum de păstrarea de 12 luni (și pentru invitațiile șterse), restul nu | De decis: ștergere definitivă la N zile după soft delete (job pe beat, ca păstrarea galeriei) |
| B94 | 🟡 | `core/templates/utilizator/galerie_foto.html:473-477,556,601-608` | Pagina „Galerie” din dashboard e doar machetă: câmpul de upload (`#upload`, și zona de drop cu `onclick=` inline), „Aprobă” și „Șterge selectate” nu au niciun handler JS — selectezi fișiere și nu se întâmplă nimic. Organizatorul poate încărca/modera doar din galeria publică (preview) | Redesign-ul galeriei (S8, partea de design): butoanele legate la API-urile existente (upload direct, `galerie_moderare`) |
| B83 | 🟡 | `core/urls/{dar_digital,ecard,playlist,sondaje,transport,wishlist}.py` + exporturile playlist/sondaje/etichete | Funcțiile ascunse la lansare (flag OFF → 404 azi) au rute publice `/inv/<x>/…` care nu verifică publicarea, parola invitației și `noindex`, iar exporturile lor nu cer pachetul Complet. Inofensiv cât timp flag-urile sunt OFF | La reactivare (După lansare): `publicare.invitatie_vizibila` + `galerie_deblocata` + `@noindex`, `lipseste(…, EXPORTURI)` |
| B74 | 🟢 | `core/templates/legal/privacy.html` | Pagina de confidențialitate pomenește dreptul la ștergere, dar nu dă pașii concreți („Cont → Setări → Șterge contul”) — Meta îi cere pentru „Data deletion instructions URL” al aplicației Facebook. Text juridic: decizia de conținut e a lui Laurențiu | S9 (pagini legale); textul trebuie gata înainte de aplicația Facebook (CE_FACE pasul 11) |

**Neverificat încă** (necesită staging, S2): plată Stripe reală + webhook, upload galerie de la invitat cap-coadă (a dat 403 fără token de acces — de confirmat că e comportamentul corect), emailuri, login Google/Facebook, UX pe mobil.

---

## 💀 Cod mort

| ID | Ce | Dovadă | Stare |
|---|---|---|---|
| M01 | `setup_project.py` | Script de scaffolding inițial, nefolosit de aplicație | [x] șters (9af1e46) |
| M02 | `code.html`, `screen.png` (rădăcină) | Mockup-uri exportate, nereferite | [x] șters (9af1e46) |
| M03 | `typing_extensions.py`, `*.dist-info/`, `bin/`, `include/` | Pachete Python comise din greșeală | [x] șters (f775d34) |
| M04 | `core/templates/vizionare_invitatie.html` | Confirmat de `genereaza_mapa` (2026-11-15): niciun `render`/`include`/`extends`, niciun f-string care să-l potrivească, nu e sub `modele/` | [x] șters (d8b80b4) |
| M05 | `core/templates/editeaza_invitatie.html` | Confirmat de `genereaza_mapa` (2026-11-15): niciun `render`/`include`/`extends`, niciun f-string care să-l potrivească, nu e sub `modele/` | [x] șters (d8b80b4) |
| M06 | `core/templates/utilizator/catalog_dashboard.html` | Confirmat de `genereaza_mapa` (2026-11-15): niciun `render`/`include`/`extends`, niciun f-string care să-l potrivească, nu e sub `modele/` | [x] șters (d8b80b4) |
| M07 | `core/templates/utilizator/alege_sablon.html` | Confirmat de `genereaza_mapa` (2026-11-15): niciun `render`/`include`/`extends`, niciun f-string care să-l potrivească, nu e sub `modele/` | [x] șters (d8b80b4) |
| M08 | `core/templates/utilizator/setari.html` | Confirmat de `genereaza_mapa` (2026-11-15): niciun `render`/`include`/`extends`, niciun f-string care să-l potrivească, nu e sub `modele/` | [x] șters (d8b80b4) |
| M09 | `core/views/invitations.py:6` `from uuid import UUID`, `:29` `_resolve_invitation` | Importuri nefolosite (`grep` în fișier: doar linia de import; funcția folosește `_UUID` local) | [x] șters (d8b80b4) |
| M10 | `core/views/_base.py` — ~40 de importuri nefolosite + re-exporturi fără consumatori | `grep`: niciun import din `_base` după mutarea în `core/services/` | [x] șters (e8208cf) |
| M11 | 13 fișiere statice: `login.css`, `register.css`, `scripts/app.js`, `styles_utilizator/{alege_sablon,budget,dashboard,galerie_foto,grupuri,info_nunta,invitatiile_mele,organizare_mese,raspunsurile_mele,whatsapp}.css` | `genereaza_mapa` → „Fișiere statice nereferite”: nici calea, nici numele (ca cuvânt întreg) nu apar în niciun template/Python/JS/CSS/JSON. Resturi de dinainte de „Consolidate CSS” (6dc9c29); paginile folosesc `base_dashboard.css` + stiluri inline | [x] șters (f70dcda) |
| M12 | `core/emails.py`: 6 funcții de email fără apelanți | 0 apeluri; `genereaza_mapa` le arăta șabloanele ca nereferite | **Decizie S2 (Laurențiu, 2026-11-16):** `send_gallery_upload_notification` și `send_first_view_notification` (cu B68) [x] șterse (`a474622`); `send_welcome_email`, `send_rsvp_notification`, `send_payment_receipt` se conectează în S2; `send_raport_post_eveniment` rămâne (linkuri absolute), se conectează în S7 (email după eveniment cu oferta de galerie) · 2026-11-16 (S7): raportul de după nuntă e conectat (`core.tasks.email_raport_post_eveniment`) — nu mai e nereferit |
| M13 | `core/views/exports.py` `_render_page` | Niciun apel (view-urile au cod Playwright inline) | [x] șters (d3d23e0) |
| M14 | `LINK_RE` din formularul invitației | Regex nefolosit (`grep`) | [x] șters (662d930) |
| M15 | `_model_has_field` din `core/views/_base.py` | Dublură; `core/utils.py` are propria definiție, folosită acolo | [x] șters (e8208cf) |
| M16 | `core/utils.py` | Niciun import (`grep` în `core/`, `proiect/`, template-uri); conținea o versiune veche a logicii de acces (`_get_accessible_events` doar după `owner`, fără colaboratori), dublură a `core/services/acces.py` | [x] șters (623880c) |
| M17 | Turul vechi de pornire din `utilizator/base_dashboard.html` (5 ecrane „Bun venit pe Fiori Uniti Events Planner”, ~100 linii JS inline) + `.onboard-*` din `base_dashboard.css` + ruta `cont/onboarding/gata/` (`onboarding_done`) | Înlocuit de onboarding-ul real (S4). După el, turul mai apărea doar colaboratorilor (cu text greșit: „Creează prima ta invitație”), iar ruta lui marca onboarding-ul ca terminat fără invitație | [x] șters (`c9d279c`) |
| M18 | `core/management/commands/creeaza_cont_test.py` + `core/tests/test_comenzi.py` + `CONT_TEST_*` din `.env.example` | Înlocuit de `creeaza_cont_demo` (decizie Laurențiu, 2026-11-16): descărca poze de pe internet, cerea credențiale în `.env` | [x] șters (aace52f) |
| M19 | `core/services/galerie.py`: `_compress_gallery_image` + `GALLERY_MAX_MP` (+ `CompresieTest` din `core/tests/test_servicii_galerie.py`) | Înlocuite de `services/galerie_procesare.py` (5a); `grep -rn _compress_gallery_image` → doar testele proprii, niciun apel din cod | [x] șters (02f299a) |

Notă: template-urile din `core/templates/modele/` sunt referite dinamic prin `Templates.template_url` din DB — **nu sunt cod mort**.

---

## 📏 Fișiere de spart (peste limită)

Lista completă și actualizată: `MAPA.md` → „⚠️ Avertismente” → „Fișiere peste limita de linii” (51 de fișiere la 2026-11-15).

Python (S1): ~~`proiect/settings.py`, `core/models.py`, `core/urls.py`, `core/forms.py`, `core/views/gallery.py`, `budget.py`, `invitations.py`~~ (sparte, vezi „Rezolvate”/pașii S1) · niciun fișier Python peste limită · funcții > 50 linii rămase: `raspunsurile_mele` (198), `mese_export_pdf` (126), `activitate_log` (117), `budget_category_detail` (57) și altele — la redesign-ul ecranelor (S8)

Template-uri / CSS / JS (la redesign, S3–S8): `index.html` 1745 · `utilizator/info_nunta.html` 1325 · `utilizator/organizare_mese.html` 1219 · `styles_utilizator/base_dashboard.css` 1188 · `raspunsurile_mele.html` 932 · `public/gallery_public.js` 995 · `public/gallery_public.html` 256 · `utilizator/statistici_galerie.html` 259 · `dashboard/budget/summary.html` 818 · `utilizator/dashboard.html` 783 · `utilizator/galerie_foto.html` 717 · `utilizator/colaboratori.html` 634 · `catalog.html` 611 · `utilizator/includes/sidebar.html` 564 · `utilizator/base_dashboard.html` 560 · `utilizator/checklist.html` 558 · `utilizator/grupuri.html` 519 · `styles_utilizator/raspunsurile_mele.css` 505
(funcțiile ascunse cu flag — transport, sondaje, wishlist — se sparg doar când sunt reactivate)

---

## ✅ Rezolvate

| ID | Data | Commit | Ce s-a făcut |
|---|---|---|---|
| B92 | 2026-11-16 | _(acest commit)_ | 🔴 (decizie Laurențiu: QR-ul e intrarea principală în galerie) QR-ul ducea la galerie fără token → invitații care îl scanau vedeau „Lipsește tokenul”. Acum: `Invitatie.galerie_cod` (192 biți, diferit de parolă, creat la prima generare a QR-ului; migrația 0069), QR → `/galerie-publica/<slug>/?cod=…`; cod valid → amprenta lui în sesiune + redirect fără cod (nu rămâne în istoric/Referer); invitatul își scrie numele → token propriu, într-un cookie HttpOnly (`fg_<id>`, 400 de zile), nelegat de RSVP; „pozele mele” și ZIP-ul merg pe token (B60/B61 neatinse). Codul valid ține loc de parola invitației, doar pentru galerie. Organizatorul (Statistici galerie): „Regenerează codul QR” (QR-ul vechi → refuz prietenos, tokenurile emise rămân) și „Oprește încărcările” (`galerie_incarcari_oprite`, galeria rămâne vizibilă; refuză și inițierea upload-ului direct în R2). `cod=`/`token=` mascate în loguri (filtru pe toate handler-ele) și în Sentry (`before_send`, `before_send_transaction`) — `proiect/ascundere.py`. Intrarea limitată la 20/h per invitație + IP |
| B98 | 2026-11-16 | _(acest commit)_ | 🟡 Găsit la B92: `gallery_public.js` `ensureAccess` sărea verificarea accesului dacă `sessionStorage` avea „ok” → la reîncărcarea paginii, butoanele de încărcare și „Pozele mele (ZIP)” nu mai apăreau (CAN_UPLOAD rămânea false). Scurtătura e scoasă; verificarea e un POST mic |
| B95 | 2026-11-16 | (227382c) | Respingerea la moderare și cererea de ștergere aprobată ștergeau doar rândul din DB: fișierul (și varianta web) rămânea în stocare — inclusiv poza pe care un invitat ceruse s-o șteargă (GDPR) și costuri R2 fără nicio referință. Acum `services/galerie.sterge_media` șterge rândul și, după commit, ambele fișiere |
| B96 | 2026-11-16 | (227382c) | Regresie din 5a (managerul implicit arată doar „gata”): la ștergerea contului, anonimizarea numelui celui care a încărcat și exportul GDPR al uploadurilor omiteau fișierele în procesare / încărcare. Ambele folosesc acum `GalleryMedia.toate` |
| B72 | 2026-11-16 | (9a078f4) | Limita Cloudflare de 100 MB pe cerere nu mai contează în prod: fișierele urcă direct din browser în R2 (endpoint-ul S3 al R2, nu prin fioriuniti.ro), fiecare cu cererea lui — un PUT până la 25 MB, multipart cu părți de 10 MB peste (video până la 500 MB). Upload-ul prin server rămâne doar local (fără R2), cu limita veche de 25 MB |
| B93 | 2026-11-16 | (9a078f4) | Organizatorul nu putea încărca nimic din galeria publică: JS-ul căuta `#guestUploadBar`/`#uploadBtn`, care nu existau în template, iar în modul preview `ensureAccess` ieșea înainte de `showUploadControls()`. Acum butonul „Încarcă poze” apare în bara galeriei (preview), testat în Chromium cap-coadă |
| B56 | 2026-11-16 | `a75e639` | Tipul fișierelor din galerie se stabilește după conținut (semnătura din primii octeți: JPEG/PNG/WEBP/HEIC, MP4/MOV), în procesarea din fundal, înainte ca fișierul să apară în galerie. Nepotrivire (ex. HTML/SVG declarat `image/jpeg`, video declarat poză) → `respins` și fișierul șters din stocare. Pozele mai trec și prin Pillow (o semnătură bună cu conținut corupt e respinsă). Pe drum: procesarea veche ÎNLOCUIA originalul cu un JPEG de 2 MP (și lăsa fișierul vechi orfan) — acum originalul rămâne, iar varianta web (2048 px, fără EXIF/GPS) e separată |
| B86 | 2026-11-16 | `9a13f95` | Un singur plan de mese per invitație (`SeatingPlan.invitatie` OneToOne; `owner` → `actualizat_de`), comun mirilor și colaboratorilor. Migrații 0061 (câmpuri) → 0062 (date: rămâne planul owner-ului, altfel cel mai recent; copiile colaboratorilor și planurile fără invitație se șterg) → 0063 (schema), separate pentru că PostgreSQL refuză CREATE INDEX / ALTER TABLE după modificări de rânduri în aceeași tranzacție (prins de testul de migrare rulat pe Postgres). `versiune`: salvarea peste o versiune veche dă 409 („modificat între timp”), nu suprascrie. Logica în `services/mese.py`; view-ul de 125 de linii a scăzut la ~25. Exportul PDF și etichetele folosesc planul comun |
| B91 | 2026-11-16 | `9a13f95` | 🟡 Găsit la B86: API-ul planului verifica doar accesul la invitație, nu permisiunea → cu planul comun, fotograful/vizualizatorul l-ar fi putut modifica. Editarea cere acum `manage_guests` (403 altfel; pagina arată planul doar în citire). Fără `?inv=`, API-ul crea un plan „orfan” fără invitație → acum 404 |
| B89 | 2026-11-16 | `ad350e6` | 🔴 Găsit de testul în browser: pagina publică a galeriei nu seta cookie-ul CSRF → un invitat venit direct pe link (ex. QR-ul de la nuntă) primea 403 HTML la verificarea accesului, afișat ca „Unexpected token '<'…”: nu putea intra în galerie, încărca poze sau scrie în guestbook. `@ensure_csrf_cookie` pe pagină; răspunsurile care nu sunt JSON dau un mesaj prietenos |
| B90 | 2026-11-16 | `ad350e6` | 🟡 Galeria publică cerea `media/?page=1` în buclă (~55 de cereri în 2,5 s) la o galerie goală sau după o eroare: `page` rămânea 0, iar observatorul de scroll relansa încărcarea. Oprit după primul răspuns gol sau eroare; test în browser (≤ 1 cerere) |
| B88 | 2026-11-16 | `e756349` | 🔴 Găsit la plafonul RSVP: **doar 1 din 14 șabloane de invitație afișa mesajele** → pe celelalte 13, un RSVP fără nume, după termen, cu Turnstile picat sau peste limita de cereri părea trimis, dar nu se salva nimic, iar invitatul nu afla. Acum mesajele apar în `modele/_public_nav.html` (inclus în toate), cu `role="alert"`, text 16px, contrast AA; blocul propriu din `belvedere_nocturn` scos (altfel dublat). Test pe fiecare șablon + verificat în Chromium pe mobil. Apoi (același branch): mesajele stau lângă formular și nu dispar singure — vezi „Decizii luate” |
| B84 | 2026-11-16 | `58119b4` | `GALLERY_MAX_MEDIA_PER_INVITATION` 500 → 10.000 (decizie Laurențiu): la 50 GB cu originale de ~5 MB. Rămâne doar protecție anti-abuz; limita comercială e spațiul (`pachete.GALERIE_MB`) |
| B77 | 2026-11-16 | `e71e8c4` | `python-dateutil==2.9.0.post0` în `requirements.txt`; sugestiile și onboarding-ul folosesc același serviciu (`services/checklist.py`), fără ramura care lăsa sarcinile fără termen. Checklist pe luni generat la onboarding (35 de sarcini, termen relativ la data exactă sau estimată, termen în trecut → azi), recalculat la schimbarea datei pentru sarcinile generate și nebifate (semnal pe `Invitatie`, toate căile de salvare). Sarcinile de Starea Civilă au explicația în `detalii` |
| B87 | 2026-11-16 | `c1b23e5` | 🔴 Găsit la verificarea onboarding-ului în Chromium: constructorul de select-uri personalizate (`.csel`, în `scripts/site.js` și inline în `base_dashboard.html`) crea butonul, dar **nu-l adăuga în pagină** → orice `<select>` era invizibil pe tot site-ul: tipul evenimentului pe `/contact/` (obligatoriu → formularul nu se putea trimite), filtrele de răspunsuri, moneda bugetului, rolul colaboratorului, comutatorul de invitație. Reparat în ambele copii; verificat în Chromium (toate select-urile vizibile, alegerea ajunge în select-ul nativ, 0 erori JS) + test de regresie. Constructorul duplicat rămâne de unificat la redesign (S3) |
| B85 | 2026-11-16 | `24ca9e2` | 🟡 Deduplicarea notificărilor (tip + invitație, 5 minute) ascundea al doilea RSVP venit în 5 minute. Acum se deduplică doar notificarea identică (și titlul). Test care pică fără reparație |
| B12 | 2026-11-16 | `ef33b88` | Paywall real, un singur loc: `services/pachete.py` (`drepturi(invitatie)` — drepturile țin de invitație, deci și de colaboratori). Aplicat: publicare (pachet plătit + șablon permis + email confirmat), colaboratori (Complet+), toate exporturile — buget CSV/PDF/categorie, PDF mese, PDF desfășurător, RSVP CSV (Complet+; exportul GDPR rămâne gratuit), galerie — paginile organizatorului, upload, rutele publice, cota din pachet (Premium / add-on; 50 GB după corecția din 2026-11-16), token de galerie la RSVP doar cu galerie; branding (`afiseaza_branding`, footer-ul vine în S5); limita de invitați soft la RSVP (salvat + anunț o singură dată), strictă la adăugarea manuală — înlocuită apoi de plafonul comun de 1000 (vezi „Decizii luate”). Răspuns la funcție lipsă: pagină sau JSON, 402. `Templates.premium` (0058), niciun șablon marcat. Test-matrice pachet × rută (`test_pachete.py`) |
| B29 | 2026-11-16 | `ef33b88` | Limita de creare: cel mult o invitație activă **fără pachet** per cont (`poate_crea_invitatie`). Ștergerea + recrearea nu mai aduce nimic gratuit (publicarea cere pachet), deci limita nu se mai poate ocoli |
| B76 | 2026-11-16 | `ef33b88` | 🔴 (era 🟡) Formularul de pe `/preturi/` nici nu trimitea `inv_id` → **orice plată reală rămânea fără invitație**. Acum: `/preturi/?inv=`, altfel singura invitație a userului, altfel listă de alegere; checkout-ul refuză fără invitație proprie, cu același pachet sau unul mai mic, și add-on-ul Galerie dacă galeria e deja inclusă sau invitația nu are pachet |
| B82 | 2026-11-16 | `ef33b88` | 🟡 `/inv/<x>/timeline/` (desfășurătorul public): `get_object_or_404(id=<text>)` → **500** pentru orice link care nu e slug sau UUID; plus fără verificarea parolei invitației (vizibil fără parolă), fără publicare, fără `noindex`. Acum aceleași reguli ca invitația |
| B80 | 2026-11-16 | `1f345d7` | 🟡 Găsit la publicare: paginile publice de invitație (șabloanele `modele/*`) și galeria publică **nu aveau `noindex`** în producție (meta doar pentru `is_public=False`; header doar pe staging) — contrar regulii GDPR din CLAUDE.md. Acum `X-Robots-Tag: noindex, nofollow, noarchive` pe invitație, RSVP și galerie (`views/decoratori.noindex`), indiferent de șablon |
| B81 | 2026-11-16 | `1f345d7` | 🟢 Hub-ul și „Invitațiile mele” afișau „Publicată” / filtrau „live” după `rsvp_activ` (RSVP pornit), nu după publicare. Acum după `publicata_la` |
| B46 | 2026-11-16 | `21132fd` | Un cont fără onboarding și fără nicio invitație accesibilă e trimis la `/cont/onboarding/` de pe orice pagină de organizare (`OnboardingMiddleware`, o verificare pe sesiune), nu mai primește 404 pe `/buget/` etc. Înregistrarea duce la onboarding (un `next` sigur are prioritate — ex. acceptarea colaborării); conturile Google/Facebook noi: `ACCOUNT_SIGNUP_REDIRECT_URL`. Contul, plățile, paginile publice și acceptarea colaborării rămân accesibile |
| B18 | 2026-11-16 | `3b567a3` | Înregistrare cu email + parolă (un câmp, cu afișare) + termeni (`Profile.termeni_acceptati_la`, migrația 0054). Login doar cu email (backend allauth, `ACCOUNT_LOGIN_METHODS={'email'}`); adminul Django rămâne pe username. Username-ul e aleator (`u_<16 hex>`, fără date personale), și pentru conturile Google/Facebook (`AdaptorCont.populate_username`). Email unic indiferent de majuscule: index `LOWER(email)` pe emailurile nevide (0055, cu verificare prealabilă a duplicatelor). Rate limit-ul de login pe IP + email |
| B78 | 2026-11-16 | `3b567a3` | Username-ul nu se mai afișează: `services/utilizator.nume_afisat` (nume complet sau email) + filtrul `nume_afisat` în factură, setări, colaboratori, plăți, jurnal; saluturile din emailuri folosesc doar prenumele, altfel salut fără nume. Ștergerea contului se confirmă cu emailul („ȘTERGE” pentru cont fără email) |
| B79 | 2026-11-16 | `3b567a3` | 🟡 Găsit la B18: la schimbarea emailului din setări, adresa veche rămânea în `EmailAddress` (allauth) → login posibil în continuare cu adresa veche. Acum adresele vechi se șterg la schimbare |
| B75 | 2026-11-16 | `e6ea0a1` | `STATICFILES_DIRS` scos (dubla finder-ul de aplicații). Verificat: același set de fișiere colectate (diff gol), 0 avertismente „Found another file”, MAPA neschimbată |
| B01 | 2026-11-15 | `c3b2942` | `requirements.txt` complet (cryptography, reportlab, django-ratelimit + pachetele din plan); `playwright` neadăugat (depinde de B13). Verificat în venv nou |
| B02 | 2026-11-15 | `c3b2942` | Rezolvat de B01 (pachetul lipsea); cod neschimbat. Testele de login, inclusiv rate limit, trec |
| B03 | 2026-11-15 | `eca310f` | `login(..., backend=ModelBackend)` la înregistrare |
| B04 | 2026-11-15 | `0c39a00` | Scos `url("hero.jpg")` (fișierul n-a existat niciodată); collectstatic trece |
| B23 | 2026-11-15 | `e4c6a56` | `STORAGES["default"] = FileSystemStorage`; smoke cu toate pozele trece pentru cele 11 rute afectate |
| B05 | 2026-11-15 | `02dfc51` | Ghilimele tipografice (”) folosite ca delimitatori în secțiunea de confirmare → ASCII — **apoi anulat: șablonul vechi scos din DB (0049, fefd17d) și fișierele șterse (d7b1c76); șabloanele se înlocuiesc în S5** |
| B06 | 2026-11-15 | `f114f3c` | Ghilimeaua de închidere a citatului restaurată (”) — **apoi anulat: șablonul vechi scos din DB (0049, fefd17d) și fișierele șterse (d7b1c76); șabloanele se înlocuiesc în S5** |
| B07 | 2026-11-15 | `938857c` | Idem B06 — **apoi anulat: șablonul vechi scos din DB (0049, fefd17d) și fișierele șterse (d7b1c76); șabloanele se înlocuiesc în S5** |
| B08 | 2026-11-15 | `27446a4` | Expresie Python → `{% with %}`/`{% if %}`; `slice:"-1"` → `slice:"-1:"`; test de acord de gen — **apoi anulat: șablonul vechi scos din DB (0049, fefd17d) și fișierele șterse (d7b1c76); șabloanele se înlocuiesc în S5** |
| B09 | 2026-11-15 | `d2cbada` | Migrația 0048: șterge șablonul fără fișier; invitațiile care îl aveau trec pe `nunta_minimalist.html` — **apoi anulat: șablonul vechi scos din DB (0049, fefd17d) și fișierele șterse (d7b1c76); șabloanele se înlocuiesc în S5** |
| B10 | 2026-11-15 | `8d73ffe` | `description` → `detail`; test pe conținutul exportului |
| B16 | 2026-11-15 | `e928289` | `TEST_RUNNER` propriu: `SECURE_SSL_REDIRECT=False`, statice fără manifest; smoke/șabloane cer explicit manifestul de producție |
| B32 | 2026-11-15 | `fa51da2` | Credențiale din `.env` (`CONT_TEST_USERNAME`/`CONT_TEST_PAROLA`), refuză fără ele, parola nu mai e afișată. **Istoria git nu e rescrisă: parola veche rămâne în commit-urile vechi → de considerat compromisă.** Rămâne: verificarea SSL dezactivată la descărcarea pozelor (vezi B39) |
| B34 | 2026-11-15 | `1b35fd5` | `core/services/parametri.uuid_valid` aplicat la sursă; smoke extins cu `?inv=nu-e-uuid` (30 de rute afectate) |
| B35 | 2026-11-15 | `3c69504` | `og-image.png` nou (Pillow, temporar până în S5) + `img/placeholder-4x3.png` neutru; test nou `test_static_refs.py` (`5060777`) pentru toată categoria |
| B21 | 2026-11-15 | `d7b1c76` | Devenit irelevant: `aurfiligranregal.html` șters ca cod mort (decizia S5) |
| B36 | 2026-11-15 | `d7b1c76` | Idem B21 |
| B37 | 2026-11-15 | `8f63b1a` (+ teste) | Pagini 404/500 proprii recuperate de pe branch-ul de audit (`d0664b3`). Testat: `/inv/link-gresit/`, `/galerie-publica/link-gresit/`, rută inexistentă → 404 propriu cu `noindex`; eroare neprevăzută → 500 propriu (standalone, nu depinde de request); verificat și în Chromium headless |
| B39 | 2026-11-15 | `d14f042` | Refuză cu DEBUG=False; verificare SSL activă (certifi) |
| B13 | 2026-11-15 | `2e2f2a1` | Varianta B: `core/features.py` + flag `export_invitatie` OFF (butoane ascunse, rute 404). Export generat din șabloanele noi → „După lansare” |
| B11 | 2026-11-15 | `529a8f6` | `core/services/cont.py::anonimizeaza_cont`: plăți păstrate (`SET_NULL` + `client_nume/email`, migrațiile 0050–0051), invitații + fișiere șterse, user anonim, sesiuni închise, allauth curățat, scos din colaborări, email de confirmare. 9 teste |
| B45 | 2026-11-15 | `ae99b1c` | Schimbarea monedei bugetului dădea 500 (`ModelForm.save(update_fields=…)`); găsit de testele de caracterizare |
| B48 | 2026-11-15 | `8b631aa` | `/inv/<slug>/confirmare/` salva RSVP după termen / dezactivat / pe invitație expirată / ocolind parola; acum aceleași reguli ca pagina invitației |
| B49 | 2026-11-16 | `3ee435b` | Regresie introdusă de mine la settings: `.env.example` avea comentarii pe aceeași linie cu valoarea → `ValueError` la pornire cu `.env` copiat. Comentarii mutate deasupra; test care copiază `.env.example` ca `.env` și rulează `check`; prod forțează SMTP; `test_setari` nu mai citește `.env`-ul local (`ENV_DIR`) |
| B51 | 2026-11-16 | `6c0dbf6` | 🔴 Regresie introdusă de mine la spargerea `gallery.py` / `rsvp.py` în pachete: `from ._log import log_activity` din interiorul funcțiilor rămăsese neajustat → `ImportError` (500) la aprobarea/respingerea pozelor (respingerea nici nu mai ștergea poza), la ștergerea unui răspuns RSVP și la marcarea prezenței. Reparat + `test_importuri.py` (rezolvă toate importurile relative, inclusiv cele locale) + `test_jurnal_activitate.py` |
| B52 | 2026-11-16 | `69ddccc` | 🟢 `notificare_citita` răspundea 200 `{"ok": true}` pentru notificarea altui user (fără să o modifice — filtrul pe user era corect). Acum 404. Găsit de `test_acces_izolare.py` (44 de rute × GET/POST: singura abatere) |
| B54 | 2026-11-16 | `ff10040` | `core/emails.py` loga adresa destinatarului în clar la fiecare email (contrar regulii GDPR din CLAUDE.md); acum doar subiectul |
| B55 | 2026-11-16 | `aa47b77` | Upload-ul invitatului cu `multipart` fără fișiere dădea 500 (`RawPostDataException`: `request.body` citit după `request.FILES`). Corpul e citit ca JSON doar la `application/json` |
| B40 | 2026-11-16 | `0900186` | 🟡 Niciun antet CSP nu se trimitea (django-csp 4 ignoră `CSP_*`). Acum `CONTENT_SECURITY_POLICY_REPORT_ONLY` în formatul 4.0 (`proiect/settings/csp.py`), nonce în `script-src` (nu în `style-src`: ar anula `'unsafe-inline'`), raportare la `/csp-report/` (logat fără query string, 16 KB max, 120/min/IP). Verificat în Chromium: încălcare forțată → raport logat; paginile funcționează. **Rămâne pentru S10 (blocare):** 12 șabloane cu handler-e inline; Chrome le raportează abia când se declanșează evenimentul → auditul trebuie făcut cu clickuri, nu doar cu încărcarea paginilor |
| B71 | 2026-11-16 | `23ebb65` | 🔴 `gunicorn` lipsea din `requirements.txt` → pe server aplicația nu avea cu ce porni. Adăugat `gunicorn==27.0.1`, verificat că servește `/healthz/` |
| B73 | 2026-11-16 | `af818ab` | 🟡 `ADMINS = []` → `mail_admins()` (notificarea cererilor de contact, `fail_silently=True`) nu trimitea nimănui: cererile ajungeau doar în DB. Acum `ADMINS` din `.env` (`Nume:adresa,…`), iar `check --deploy` avertizează (și `deploy.sh` se oprește) dacă e gol |
| B70 | 2026-11-16 | `f4ceb17` | 🔴 **Formularul de pe `/contact/` nu trimitea nimic la server**: JS-ul avea `// TODO: înlocuiește cu endpoint-ul real` + `setTimeout(600)` și afișa „Mulțumim! Mesajul a fost trimis” → toate cererile de contact se pierdeau. Acum `fetch` JSON (cu CSRF) spre `/contact/submit/`, erorile serverului sunt afișate. Verificat în Chromium: POST 200, cererea în DB |
| B20 | 2026-11-16 | `febc797` | 🟡 Conturi sociale: Google se unește automat cu contul existent la același email (verificat de Google); Facebook nu (nu garantează verificarea → risc de preluare a contului) — conectare manuală din „Conturi conectate”. Contul social nou primește `Profile` (onboarding nebifat) și bun venit. Verificarea emailului: trimisă la înregistrare, nu blochează contul, obligatorie la plată (la publicare din S7: `poate_publica`, test pregătit); linkul de confirmare din `SITE_URL`, trimis prin Celery |
| B69 | 2026-11-16 | `bb8fe17` | 🔴 **Resetarea parolei trimitea linkul spre `https://example.com/...`**: domeniul venea din `django.contrib.sites` (Site implicit „example.com”, niciodată setat). Acum: linkul de resetare ia domeniul și protocolul din `SITE_URL`; Site-ul e sincronizat din `SITE_URL` la fiecare `migrate` (allauth); prefixul subiectelor allauth „Fiori Uniti — ” |
| B14 | 2026-11-16 | `8177c5f` | 🟡 Media pe disc local în prod → Cloudflare R2, două bucket-uri (`core/stocare.py`, zonă aleasă pe câmp): PUBLIC (poze invitație, blog, șabloane; `media.fioriuniti.ro`, fără semnătură, cache 1 an) și PRIVAT (galerie, chitanțe, avatare; URL semnat 1h; și `default`). `og:image` reparat (`url_absolut`: `{{ site_url }}{{ url }}` ar fi dat „https://fioriuniti.rohttps://media…”). Migrația 0053 doar pe stare |
| B19 | 2026-11-16 | `50769e6` | 🟡 Rate limit și pe înregistrare (5/oră/IP), resetare parolă (5/oră/IP + 3/oră/email), contact (5/oră/IP), RSVP (30/oră pe invitație + IP). Formularele allauth paralele (`/social/login|signup|password/reset/`) trimit acum la view-urile proprii — altfel ocoleau limitele |
| B25 | 2026-11-16 | `50769e6` | 🟡 Rate limit pe IP-ul real: nginx pune în `X-Real-IP` IP-ul din `CF-Connecting-IP` (doar de la IP-uri Cloudflare), Django citește `RATELIMIT_IP_META_KEY`; contoare în Redis (comune worker-ilor). Login: 10/5 min pe IP + cont, 100/5 min pe IP (CGNAT). Răspuns 429 |
| B33 | 2026-11-16 | `50769e6` | 🟢 Hash-ul de IP al vizitelor: HMAC cu `SECRET_KEY` și sare per invitație (nu SHA-256 simplu, inversabil pentru IPv4), din IP-ul real; `X-Forwarded-For` nu mai e crezut |
| B24 | 2026-11-16 | `7c2d027` | 🔴 `SECURE_SSL_REDIRECT` fără `SECURE_PROXY_SSL_HEADER` → buclă infinită de redirect în spatele nginx/Cloudflare. Prod: `SECURE_PROXY_SSL_HEADER = X-Forwarded-Proto` (nginx îl suprascrie mereu), `CSRF_TRUSTED_ORIGINS` din `ALLOWED_HOSTS`. Test în subproces cu setările de prod: HTTP → 301, HTTPS de la proxy → fără redirect (pe codul vechi: 301 din nou) |
| B50 | 2026-11-16 | `5c8fc11` | 🔴 Migrațiile nu rulau pe PostgreSQL (`0002`: `cannot cast type bigint to uuid`). Patch doar pentru PostgreSQL (excepție aprobată, vezi „Decizii luate”). Verificat: `migrate` complet pe Postgres 16 gol (86 de migrații, 51 din `core`), toate testele pe Postgres, `migrate` pe o copie SQLite existentă → schema și datele identice (hash), SQL-ul lui 0002 pe SQLite identic cu cel vechi |
| B64 | 2026-11-16 | `1611342` | 🟡 CSV/formula injection în toate cele 5 exporturi CSV (RSVP, buget ×2, playlist, sondaje): celulele text care încep cu `= + - @ tab CR` primesc apostrof (`services/csv_sigur.py`). Numerele (int/Decimal/float) rămân numere, ca sumele negative din buget să se poată aduna în Excel |
| B60 | 2026-11-16 | `f9e9d48` | 🟡 Accesul la galerie era legat de **numele** invitatului: un RSVP „nu” cu numele altcuiva îi retrăgea accesul, un RSVP „da” cu același nume îi primea tokenul. Acum tokenul se refolosește doar dacă e al răspunsului sau e în sesiunea browserului care trimite (un token revocat nu se reactivează); căutarea după nume (`_find_token_by_guest`) a fost scoasă |
| B61 | 2026-11-16 | `f9e9d48` | 🟡 ZIP-ul „pozele mele” alegea fișierele după `uploader_name` (text liber). Acum `GalleryMedia.access_token` (migrația 0052) reține tokenul cu care s-a încărcat, iar ZIP-ul filtrează după el. Fișierele încărcate înainte de 0052 nu au token și nu mai apar în ZIP-ul invitatului (nu există date în producție) |
| MAPA-1 | 2026-11-16 | `bdb6c26` | Generator MAPA, fals-negativ: orice șir din Python care arăta a template conta ca referință → șabloanele funcțiilor de email moarte (M12) apăreau ca referite. Acum contează doar render/render_to_string/get_template/select_template/TemplateResponse, `template=` / `*template_name=`, atribuirea `template_name = …`, plus lista explicită (modele/* din DB, implicite Django), și doar din funcții la care ajunge ceva. Reparație permisă în faza 2 (defecțiune) |
| B58 | 2026-11-16 | `dcb6196` | 🔴 Galeria unei invitații **cu parolă** era vizibilă fără parolă: pagina `/galerie-publica/<slug>/` punea prima pagină de poze direct în HTML (doar API-ul de media verifica parola), iar guestbook-ul nu verifica deloc. Acum pagina redirecționează spre invitație (formularul de parolă), media și guestbook-ul dau 403 până la deblocare (`services/galerie_publica.galerie_deblocata`) |
| B59 | 2026-11-16 | `dcb6196` | 🟢 `galerie_publica_access_api` dădea 500 la un corp JSON care nu e obiect (ex. `[1]`) |
| B62 | 2026-11-16 | `daf2971` | 🟢 `/raspunsuri/`: `?grup=abc` și un `invitatie_id` care nu e UUID (POST) dădeau 500 (doar pentru organizatorul logat) |
| B63 | 2026-11-16 | `daf2971` | 🟢 Open redirect în acțiunile pe răspunsuri (`next=//site-strain.ro` trecea de `startswith("/")`); acum `url_has_allowed_host_and_scheme`. Exploatare grea (POST cu CSRF al organizatorului) |
| B65 | 2026-11-16 | `d960b97` | 🔴 Webhook Stripe cu `STRIPE_WEBHOOK_SECRET` gol (valoarea implicită; prod nu-l cere): semnătura HMAC cu cheie goală o poate calcula oricine → eveniment fals `checkout.session.completed` → orice `Purchase` (id-uri secvențiale) marcat plătit. Webhook-ul refuză acum fără secret |
| B66 | 2026-11-16 | `d960b97` | 🔴 Webhook Stripe: cu `stripe==15.0.1` (cel din `requirements.txt`) `StripeObject` nu mai are `.get()` → **fiecare** `checkout.session.completed` dădea 500; plata se confirma doar dacă clientul revenea pe pagina de succes. Evenimentul se citește acum din JSON după verificarea semnăturii; plus verificare `payment_status == "paid"` |
| B67 | 2026-11-16 | `d960b97` | 🟢 `stripe_create_checkout` cu `inv_id` invalid → 500 |
| B57 | 2026-11-16 | `1eaa083` | 🟢 Formularul de contact trimis ca JSON cu un câmp numeric (ex. `"guests": 50`) dădea 500 (`AttributeError` pe `.strip()`); formularul real trimite text, deci clienții nu erau afectați |
| B22 | 2026-11-15 | `f775d34`, `9af1e46`, `5972779` | Pachete pip, mockup-uri, `setup_project.py` șterse; `media/`, `stitch/`, `.vscode/` scoase din git (rămân pe disc). **Backup la `media/` și `stitch/` înainte de `git pull` pe alte clone** |
| B15 | 2026-11-15 | `f9a183a` | `plans.json`: Esențial 179 / Complet 299 / Premium 449 / Galerie 199 (add-on inactiv până în S7); limitele de invitați/MB de decis în S7 |
| B17 | 2026-11-15 | `916101e` | Provider Apple scos din `INSTALLED_APPS` și `SOCIALACCOUNT_PROVIDERS` |

---

## 📌 Decizii luate (nu se rediscută fără motiv)

- 2026-11-16 — **S7/S8 backend, aprobate de Laurențiu:**
  - **Upgrade:** prețul = prețul pachetului țintă − tot ce s-a plătit pentru invitație (pachet + add-on); dacă suma
    plătită ≥ prețul țintă, upgrade-ul e gratuit.
  - **Add-on Galerie doar pentru Esențial.** Pentru Complet, peste tot unde s-ar fi oferit add-on-ul (checkout,
    pagina 402 a galeriei, emailul de după nuntă, /preturi/), se oferă „Upgrade la Premium — 150 lei, include galeria”.
  - **`creeaza_cont_test` se șterge**, înlocuit de `creeaza_cont_demo`. **`pillow-heif`** (versiune fixă) pentru HEIC.
  - **Păstrarea galeriei — singura ștergere automată de date ale clienților:** remindere la 11 luni, cu 2 săptămâni și
    cu 2 zile înainte de ștergere (fiecare cu link direct spre arhiva ZIP); la 12 luni media e MARCATĂ pentru ștergere
    (nu mai apare în galerie); ștergerea efectivă din R2 și din DB după încă 7 zile de grație. Jobul loghează ce
    urmează să șteargă (invitație, nr. de fișiere, MB) și are o limită pe rulare (max 20 de invitații pe zi); peste
    limită se oprește și trimite alertă în Sentry. Fără dată exactă a nunții nu se atinge nimic.
  - **Galerie, tehnic:** upload direct în R2 (URL semnat; multipart pentru video); CORS și lifecycle pe bucket în
    `deploy/CE_FACE_LAURENTIU.md`. Testele folosesc **moto** ca S3 local (server HTTP real, `core/tests/s3_local.py`)
    în loc de MinIO: rulează și local, fără serviciu în CI. Limitele cunoscute: moto nu verifică semnătura URL-urilor,
    iar R2 nu acceptă upload POST cu politică de mărime — deci un invitat cu token valid poate urca un obiect mai mare
    decât a declarat până la confirmare. Apărarea e pe server: la confirmare mărimea reală (HEAD) trebuie să fie exact
    cea declarată (altfel obiectul e șters), iar ce nu e confirmat dispare în ≤ 24 h (jobul zilnic) — risc acceptat.
  - **Păstrarea galeriei, cum am aplicat-o (5c):** „ștergerea” din remindere = termenul de 12 luni, când media
    dispare din galerie (data din email); cele 7 zile de grație sunt plasa internă (restaurare prin suport:
    `pastrare_galerie --restaureaza <ID>`, de obicei cu data nunții corectată). Un reminder întârziat (job căzut)
    amână marcarea: între ultimul reminder și dispariție sunt mereu ≥ 2 zile; restanțele multiple → un singur email
    (cel mai recent). Limita de 20 e pe etapă (marcare, ștergere): peste ea nu se atinge nimic din etapa respectivă
    (nu „primele 20”) — un val e mai probabil un bug. După marcare, upload-ul e închis; ZIP-ul nu mai conține media
    marcată. Invitațiile șterse (soft delete) trec prin aceiași pași, fără emailuri.

- 2026-11-16 — **Mesajele de pe paginile publice (RSVP, galerie) nu dispar singure**, aprobat de Laurențiu: rămân
  până le închide invitatul (×, 44 px), au role `alert` (erori) / `status`, stau lângă formular (RSVP: copia principală
  lângă formular + copie vizuală sus, `aria-hidden`; galerie: lângă formularul/dialogul activ, altfel caseta de jos).
  Vizibilitatea reală e verificată în Chromium (`test_mesaje_publice_browser.py`; Playwright în CI).
- 2026-11-16 — **Istoria deja împinsă nu se rescrie** (fără amend/rebase/force push); corecțiile în commit-uri noi (CLAUDE.md).

- 2026-11-16 — **Invitați: fără limite pe pachete** (corectează limita soft pe pachet din S4/S7), aprobată de Laurențiu.
  Pachetele se diferențiază prin funcții. Un singur plafon anti-abuz, același pentru toți: 1000 de invitați
  confirmați per invitație (`pachete.MAX_INVITATI`) — **strict peste tot** (corectat tot pe 2026-11-16): adăugarea
  manuală e refuzată, iar confirmarea RSVP care l-ar depăși nu se salvează — invitatul vede „Lista de confirmări a
  acestei invitații e completă. Contactați direct mirii.”, organizatorul e anunțat o dată. Refuzurile și „poate”
  nu sunt afectate. `Plan.max_guests` scos din model (0060) și din `plans.json`.
- 2026-11-16 — **Galerie: limita de 10.000 de fișiere pe invitație** (B84), doar anti-abuz.

- 2026-11-16 — **Galerie (corectează decizia S4/S7 de 10 GB), aprobată de Laurențiu:**
  - **50 GB pe nuntă** pentru Premium și add-on-ul Galerie. Acum se schimbă doar limita (`pachete.GALERIE_MB = 51200`).
  - **Restul în S8** (cu B72 și B56): originalul pozei păstrat + variantă web generată pentru afișare (galeria arată
    varianta web, ZIP-ul și download-ul dau originalul); video până la 500 MB pe fișier; upload direct din browser
    în R2 (URL-uri semnate, multipart), fără să treacă prin server (rezolvă B72); validarea tipului după conținut
    (B56), după upload și înainte ca fișierul să apară în galerie; păstrare 12 luni de la data nunții — email la
    11 luni („descărcați arhiva”), apoi ștergere. Prelungirea plătită: „După lansare”.

- 2026-11-16 — **S4/S7 backend, aprobate de Laurențiu:**
  - **Drepturi pe pachete — „folosirea e gratuită, rezultatul e plătit”:** Gratuit și Esențial au buget, checklist,
    desfășurător, invitați/grupuri și plan de mese (editare completă). Complet și Premium: + colaboratori și toate
    exporturile (PDF plan de mese, buget CSV/PDF, RSVP CSV). Exportul GDPR e gratuit pentru toți. Publicarea cere
    pachet plătit. Premium: + șabloane premium, fără branding, galerie inclusă. Drepturile țin de invitație, nu de user.
  - **Onboarding obligatoriu, data nu:** „Nu avem încă data” cere luna + anul estimate; checklist-ul se calculează după
    estimare și se recalculează (sarcinile generate și nebifate) când se introduce data exactă.
  - **`Templates.premium`** există, dar niciun șablon nu e marcat acum — se decide în S5, la șabloanele noi.

- 2026-11-16 — **S2, aprobate de Laurențiu:**
  - **Emailuri (M12):** se păstrează bun venit, notificarea RSVP către organizator, confirmarea plății; raportul
    post-eveniment rămâne și se conectează în S7 (email după eveniment cu oferta de galerie). Șterse:
    `send_gallery_upload_notification`, `send_first_view_notification`. Toate linkurile din emailuri sunt absolute.
  - **R2 în două zone, alese pe câmp (`core/stocare.py`):** PUBLIC (bucket separat, `media.fioriuniti.ro`, cache
    Cloudflare, URL stabil) doar pentru pozele afișate pe invitație și OG; PRIVAT (URL semnat, 1h) pentru galerie,
    uploaduri de la invitați, chitanțe, avatare. Două bucket-uri, nu prefixe.
  - **Rate limit pentru CGNAT:** login pe IP + cont (10/5 min) plus global pe IP (100/5 min); RSVP pe invitație + IP
    (30/oră); înregistrare 5/oră/IP; contact 5/oră/IP; resetare parolă 5/oră/IP + 3/oră/email.
  - **Conturi sociale:** Google cu unire automată la același email; **Facebook fără** (nu garantează verificarea
    emailului → risc de preluare a contului), cu conectare manuală din „Conturi conectate”.
  - **Verificarea emailului:** nu blochează contul; obligatorie la plată (din S2) și la publicare (S7, `poate_publica`).
  - **Server:** SSH doar cu cheie, fără root și fără parole, fail2ban; ufw cu 443 doar pentru IP-urile Cloudflare.
  - **Backup:** cheia privată `age` NU stă pe server — doar în password manager (+ copie offline); test de
    restaurare obligatoriu înainte de lansare, cu cheia din password manager (data se trece aici).
  - **CI:** PR draft `s2-infra → main` deschis doar pentru CI, fără merge.

- 2026-11-16 — **B50: excepție aprobată O SINGURĂ DATĂ de la regula „nu edita migrații aplicate”** (Laurențiu). Motiv: nu există nicio bază PostgreSQL. `0002` schimbă `Invitatie.id` bigint → uuid, ceea ce pe PostgreSQL eșuează; patch-ul (`AlterIdInvitatieInUuid`) rulează SQL explicit doar pe vendor-ul `postgresql`, iar pe SQLite comportamentul e identic (SQL-ul generat e același). Regula rămâne în vigoare pentru orice altă migrație.
- 2026-11-15 — Poziționare: organizator de nuntă B2C. Lansare 26 ian 2027.
- 2026-11-15 — Reparăm codul existent, nu rescriem. Frontend: design system nou + redesign pe ~20–25 ecrane critice.
- 2026-11-15 — Django SSR + Alpine.js, fără SPA. Hosting: VPS Hetzner + Cloudflare în față. Media pe R2.
- 2026-11-15 — Prețuri: 179 / 299 / 449 lei + galerie 199 lei. Organizare gratuită, plată la publicare.
- 2026-11-15 — Aplicație nativă: după lansare. Înainte: PWA.
- 2026-11-15 — Dar digital scos la lansare (risc fiscal/legal). Apple login scos.
- 2026-11-16 — **MAPA: GATA** (faza 1 încheiată, 7e153ae): acoperă rutele (182, inclusiv allauth), view-urile, template-urile, modelele și fișierele statice; 0 fals-pozitive cunoscute; deterministă (2 rulări identice, identică și cu DEBUG=False); sondaj pe 5 rute confruntat cu codul. De acum: **faza 2 — întreținere** (CLAUDE.md).
- 2026-11-15 — Pachete: Premium `max_events=1` (preț per nuntă); add-on-ul Galerie inactiv până în S7; ~~limitele de invitați/MB se stabilesc în S7 (B12)~~ → stabilite 2026-11-16: galerie 50 GB, invitați fără limită pe pachet (plafon anti-abuz 1000).
- 2026-11-15 — M12 (funcțiile de email nefolosite) rămân până în S2; la configurarea emailurilor se decide pentru fiecare: folosită sau ștearsă.
- 2026-11-15 — **Șabloanele de invitație actuale se înlocuiesc în S5** cu o arhitectură nouă (`templates/invitatii/_base/` + partials comune + contract de date fix; 3 șabloane noi la lansare, apoi +1 la 2 săptămâni). Cele 5 stricate au fost scoase acum (0049 + ștergere fișiere); cele 14 care merg rămân **temporar**, doar pentru testarea fluxurilor — fără reparații de design sau refactorizări.
