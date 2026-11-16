# FIORIUNITI — PLAN DE LANSARE
> 16 noiembrie 2026 → **lansare luni, 26 ianuarie 2027**
> Timp disponibil: 10–12 ore/săptămână (S6 și S7 ~6 ore, sărbători)
> Regula: tot ce nu e în acest plan se face DUPĂ lansare.

Status: `[ ]` neînceput · `[~]` în lucru · `[x]` gata (verificat) · `[!]` blocat

---

## Poziționare

**„Nunta voastră, de la primul pas până la ultima poză.”**
Organizator de nuntă B2C pentru miri. Diferențiatori față de concurență (teinvita, invitera, everdate):
1. Galerie + guestbook după nuntă (nu ne oprim la RSVP).
2. Organizare împreună cu familia (nași, părinți, planner — roluri și permisiuni).
3. Design premium, ușor de folosit de oricine (inclusiv bunici pe telefon).

Model: organizarea e gratuită → plătești la publicarea invitației. Prețuri: vezi `CLAUDE.md`.

---

## S1 · 16–22 nov · Fundație și bug-uri critice

**Bug-uri care blochează clienții (prima zi):**
- [x] `requirements.txt`: adaugă `cryptography`, `reportlab`, `django-ratelimit`, `psycopg[binary]`, `django-storages`, `boto3`, `sentry-sdk`, `redis`, `celery`. Decide pentru `playwright` (vezi mai jos).
- [x] Login crapă: `django_ratelimit` lipsă (`core/views/auth.py`).
- [x] Înregistrare dă 500 după crearea contului: `login()` fără `backend` cu 2 backend-uri de autentificare (`core/views/auth.py`).
- [x] `collectstatic` eșuează: `preview_templates_css/aurfiligranregal.css` referă `hero.jpg` inexistent → în producție TOATE paginile dau 500.
- [x] ~~5 template-uri crapă la invitați~~ → reparate, apoi scoase din DB și șterse (decizie 2026-11-15, șabloanele noi în S5): `adelina_alexandru.html` (filtru `default` fără argument), `nunta_florala.html` și `majorat_royal.html` (ghilimele în `default:`), `botez_lumina.html` (expresie invalidă în template), `eden_modern.html` (fișier lipsă — șterge înregistrarea sau creează template-ul). Template `aurfiligranregal.html` există dar nu e în DB.
- [x] Export date cont (GDPR) crapă: `FieldError 'description'` pe ActivityLog (`core/views/account.py`).
- [x] Ștergere cont: `user.delete()` șterge în cascadă invitațiile și **plățile**. Înlocuiește cu anonimizare; `Purchase.user` → `on_delete=SET_NULL` (+ migrație).
- [x] Export invitație JPG/PDF dă 500 → ascuns cu feature flag la lansare (B13).
  ~~Export invitație JPG/PDF dă 500 (playwright lipsă). Decizie: generare cu Pillow/reportlab sau dezactivare la lansare — **nu** instala Chromium pe server pentru asta.~~

**Curățenie repo:**
- [x] Scoate din git: `*.dist-info/`, `bin/playwright.exe`, `typing_extensions.py`, `include/`, `code.html`, `screen.png`, `media/`. Mută `stitch/` în afara repo-ului (sau `.gitignore`). Actualizează `.gitignore`.
- [x] Settings separate: `proiect/settings/base.py`, `dev.py`, `prod.py`. PostgreSQL prin `DATABASE_URL` în prod.
- [x] Feature flags: `core/features.py` + context processor + ascundere din sidebar și URL-uri (404 când flag OFF) pentru funcțiile din lista din `CLAUDE.md`.
- [x] Scoate provider-ul Apple din `INSTALLED_APPS`.
- [x] Fixture `plans.json` actualizat la prețurile noi (Esențial 179 / Complet 299 / Premium 449 / Galerie 199).

**Harta proiectului:**
- [x] Comanda `genereaza_mapa` + primul `MAPA.md` (construit în paralel cu reparațiile din S1). Regenerat la fiecare task de aici încolo.

**Structură pe funcționalități (după bug-uri, cu smoke test identic înainte/după):**
- [x] `core/models.py` (1.216 linii) → `core/models/<functionalitate>.py`
- [x] `core/urls.py` (152 de rute) → `core/urls/<functionalitate>.py`
- [x] `core/views/gallery.py` (1.123 linii) → `core/views/galerie/` (public, upload, moderare, export)
- [x] `core/views/_base.py` (667 linii)
- [x] Peste limită, descoperite la spargere: `core/views/rsvp.py` (398), `collaborators.py` (362), `seating.py` (319); funcții > 50 de linii: `budget_summary`, `budget_export_pdf`, `invitatie_publica_by_slug` (→ services/) → helper-ele mutate în `services/` pe funcționalitate
- [x] `core/views/budget.py` (674) și `core/views/invitations.py` (641) → pachete
- [x] `core/forms.py` → `core/forms/<functionalitate>.py`
- [x] `core/tests.py` → `core/tests/test_<functionalitate>.py`

**Teste de bază:**
- [x] Repară cele 2 teste care pică (manifest static în teste → `STORAGES` simplu în test settings).
- [x] Smoke test automat: fiecare URL GET al aplicației (user logat + anonim) nu dă 500.
- [x] Teste pentru: înregistrare, login, RSVP public, randare fiecare template activ.

**Design:**
- [ ] 2–3 direcții vizuale (landing hero + dashboard + invitație/RSVP pe mobil). Decizie finală până duminică.

**Gata când:** instalare curată din `requirements.txt` pornește; `collectstatic` trece; smoke test fără niciun 500; toate testele trec; direcția de design aleasă.

---

## S2 · 23–29 nov · Infrastructură și staging

- [ ] VPS Hetzner (4 vCPU / 8 GB, Germania) + backup automat activat. — _ghid: `deploy/VPS-SETUP.md`, pașii în `deploy/CE_FACE_LAURENTIU.md` (Laurențiu)_
- [ ] Setup server după `coridoo/deploy/VPS-SETUP.md`: user non-root, firewall, PostgreSQL, Redis, nginx, gunicorn (systemd), Celery + Celery beat. — **cod gata** (S2): `deploy/VPS-SETUP.md` (adaptat din coridoo: SSH doar cu cheie, fail2ban, ufw doar Cloudflare, systemd); rămâne: execuția pe server
- [x] `deploy.sh` adaptat (pull, pip, migrate, collectstatic, restart). — `deploy/deploy.sh` (+ check --deploy și /healthz/ după restart)
- [ ] Cloudflare: DNS fioriuniti.ro + `*.fioriuniti.ro`, SSL Full (strict), cache static. — _pașii exacți în `CE_FACE_LAURENTIU.md` §3; nginx + real_ip în `deploy/nginx/`_
- [x] R2: bucket media + `django-storages`; uploadurile galeriei merg direct în R2. — **cod** (S2): două zone (publică `media.fioriuniti.ro` / privată semnată 1h), `core/stocare.py`; bucket-urile: CE_FACE §4
- [ ] Brevo SMTP + SPF, DKIM, DMARC pe domeniu. — **cod gata** (emailuri de lansare conectate, linkuri absolute, Celery); rămâne: contul + DNS (CE_FACE §6)
- [x] Sentry (backend). — cod (fără PII); DSN: CE_FACE §7
- [x] CSP în format django-csp 4.0 (`CONTENT_SECURITY_POLICY_REPORT_ONLY`), cu nonce, în mod **report-only** (B40): vedem ce ar bloca fără să stricăm nimic; raportările colectate (Sentry sau endpoint propriu).
- [x] Turnstile pe înregistrare, resetare parolă, contact, RSVP, upload galerie invitat. — cod; cheile: CE_FACE §5
- [x] Rate limit și pe înregistrare și resetare parolă.
- [ ] Proxy HTTPS (B24): `SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')` + nginx trimite `X-Forwarded-Proto`; verificat că nu apare buclă de redirect pe staging. — **cod gata + test** (S2); rămâne: verificarea pe staging
- [ ] Rate limit pe IP-ul real (B25): `RATELIMIT_IP_META_KEY` pe `CF-Connecting-IP` (doar de la IP-urile Cloudflare) + cache Redis comun pentru toți workerii gunicorn. — **cod gata** (X-Real-IP setat de nginx din CF-Connecting-IP, Redis); rămâne: verificarea pe staging
- [ ] Google OAuth + Facebook Login (aplicații create, chei în `.env`, testate pe domeniu). Unire automată de cont la același email. Utilizatorii sociali primesc `Profile` și intră în onboarding. — **cod gata** (Google unire automată, Facebook manual — decizie S2); rămâne: aplicațiile (CE_FACE §10–11)
- [x] Verificare email: nu blochează accesul, dar e obligatorie înainte de publicare/plată. — plată (S2), publicare (`s4-s7-backend`, testul pregătit e activ)
- [x] Mutat cron-urile (`send_raport_emails`, remindere) pe Celery beat. — beat: raport post-eveniment + clearsessions (remindere nu există încă)
- [ ] Staging live pe `staging.fioriuniti.ro`, **protejat cu parolă (sau Cloudflare Access) și `noindex` (header `X-Robots-Tag` + robots.txt) până la lansare** — landing-ul are încă prețuri vechi (B42, se reface în S3) și nu trebuie să apară public sau în Google. — **cod gata** (`proiect/settings/staging.py`); rămâne: serverul
- [ ] Test manual pe staging: upload galerie de la invitat cap-coadă, emailuri (bun venit, reset, RSVP, colaborator), login Google/Facebook. — lista completă: CE_FACE §15

**Gata când:** staging rulează cu Postgres + R2 + email real; un deploy nou se face cu o singură comandă; backup verificat (restaurare de probă).

---

## S3 · 30 nov – 6 dec · Design system + landing

- [ ] Design tokens (culori, tipografie, spațiere, raze, umbre) în `core/static/css/tokens.css`.
- [ ] Componente comune (butoane, input-uri, carduri, modale, toast, empty states) ca partials Django.
- [ ] `base.html` și `base_dashboard.html` refăcute pe tokens → toate paginile preiau stilul.
- [ ] Landing nou: poziționare „organizator de nuntă”, diferențiatorii, prețuri, FAQ, CTA „Începe gratuit”.
- [ ] Pagina `/preturi/` cu cele 3 pachete + add-on galerie.
- [ ] Responsive 375 / 768 / 1024 / 1440. Lighthouse mobil ≥ 90 pe landing.
- [ ] Design pentru cele 3 șabloane noi de invitație, odată cu direcția vizuală.

---

## S4 · 7–13 dec · Onboarding + dashboard

- [x] Înregistrare simplificată: email + parolă (fără username, login cu email). Checkbox acceptare termeni. — backend `s4-s7-backend` (B18); designul paginii la redesign
- [x] Onboarding de 2 minute: prenume miri → data nunții → oraș → număr estimat invitați → generează automat checklist-ul pe luni. — backend `s4-s7-backend` (data poate fi estimată: lună + an); designul paginii la redesign
- [ ] Dashboard nou: „ce aveți de făcut luna asta”, progres checklist, RSVP-uri, buget pe scurt, CTA publicare invitație.
- [ ] Sidebar curat (doar funcțiile active).
- [ ] Empty states utile pe fiecare modul.

---

## S5 · 14–20 dec · Invitație, mini-site, RSVP

- [ ] Editorul de invitație refăcut (preview live mobil/desktop, salvare automată).
- [ ] Arhitectură de șabloane: `templates/invitatii/_base/invitatie_base.html` + partials comune (RSVP, program, locații, countdown, galerie, nași/părinți) + un **contract de date fix** pentru toate șabloanele.
- [ ] Fiecare șablon nou în `templates/invitatii/<nume>/`, cu CSS propriu în `static/invitatii/<nume>/`. Șablonul definește doar aspectul, nu logica.
- [ ] 3 șabloane noi la lansare, testate pe mobil.
- [ ] Ștergerea celor 14 șabloane vechi (`modele/`) + CSS-ul și imaginile lor de preview + actualizarea fallback-ului `nunta_minimalist.html` din `invitations.py` (și migrație de date pentru invitațiile existente).
- [ ] RSVP refăcut: accesibil (text mare, butoane mari), funcționează fără JavaScript.
- [ ] `noindex` pe toate paginile `/inv/`, `/galerie-publica/`, mini-site.
- [ ] Footer viral pe invitații și mini-site: „Creat cu Fiori Uniti — organizează-ți și tu nunta gratuit” (eliminabil doar pe Premium), cu UTM.
- [ ] Open Graph corect (imagine + titlu) pentru preview frumos pe WhatsApp.

---

## S6 · 21–27 dec · SEO (Crăciun, ~6 ore)

- [ ] Unealtă publică: calculator buget nuntă (din modulul de buget) → CTA înscriere.
- [ ] Unealtă publică: checklist nuntă pe luni (din modulul de checklist) → CTA înscriere.
- [ ] Catalog `/modele/` indexabil.
- [ ] 5 articole (după verificare în Keyword Planner): texte invitații nuntă, cât se dă la nuntă, checklist, buget, plan mese.
- [ ] Google Search Console + sitemap trimis.
- *Dacă timpul nu ajunge: a doua unealtă se taie, nu data lansării.*

---

## S7 · 28 dec – 3 ian · Plăți + PWA (Revelion, ~6 ore)

- [x] **Paywall real:** invitația nu se poate publica fără pachet plătit; limitele pachetelor aplicate în cod (template-uri, colaboratori, exporturi, galerie, branding). — backend `s4-s7-backend`: `services/pachete.py` (B12, B29, B76)
- [~] Stripe Checkout live: Esențial, Complet, Premium, add-on Galerie. Webhook idempotent. — **cod gata** (mod test; add-on doar pe Esențial, webhook idempotent pe `EvenimentStripe`); rămâne: cheile live (CE_FACE §8)
- [x] Upgrade de pachet (diferența de preț). — `services/oferte.py`: prețul țintă minus tot ce s-a plătit; gratuit dacă suma ≥ prețul
- [x] Oferta de galerie la publicare + email după eveniment. — mesaj la publicare + emailul de după nuntă (beat, 1–2 zile, o singură dată), oferta după pachet (`services/oferte.py`)
- [x] PWA: service worker, manifest complet, iconițe, instalare pe ecran. — worker-ul cachează doar `/static/` (verificat în Chromium); iconițe provizorii (monograma FU), de înlocuit la S3

---

## S8 · 4–10 ian · Ecrane critice + teste

- [ ] Redesign: invitați/răspunsuri, grupuri, buget, checklist, plan de mese, galerie (organizator), colaboratori.
- [x] Galerie (decizie 2026-11-16: 50 GB pe nuntă, Premium și add-on): — backend `s7-s8-backend`; UI-ul organizatorului rămâne la redesign (B94)
  - [x] Originalul pozei păstrat + o variantă web generată pentru afișare: galeria afișează varianta web; ZIP-ul și download-ul dau originalul. — `services/galerie_procesare.py` (2048 px, fără EXIF/GPS; HEIC)
  - [x] Video până la 500 MB pe fișier. — doar prin upload-ul direct (multipart)
  - [x] Upload direct din browser în R2 (URL-uri semnate, multipart), fără să treacă prin server — rezolvă și limita de 100 MB/cerere a Cloudflare (B72). — `services/galerie_direct.py`; CORS + lifecycle: CE_FACE §4.5
  - [x] Validarea tipului după conținut, nu după `content_type` (B56): după upload, înainte ca fișierul să apară în galerie.
  - [x] Păstrare 12 luni de la data nunții: email de reamintire la 11 luni („descărcați arhiva”), apoi ștergere. — remindere la 11 luni, 14 și 2 zile; marcare la 12 luni; ștergere după 7 zile de grație; limită 20/etapă + Sentry (`services/pastrare_galerie.py`)
- [ ] Teste automate pe fluxurile critice: înregistrare → onboarding → editor → plată (Stripe test) → publicare → RSVP → răspunsul apare la organizator → upload galerie invitat → moderare.
- [ ] Verificare permisiuni: un user nu poate accesa datele altui user (test pe fiecare view cu `pk`/`id`).

---

## S9 · 11–17 ian · Beta + legal

- [ ] 3–5 cupluri reale în beta (cont gratuit Complet în schimbul feedback-ului).
- [ ] Reparare bug-uri din beta.
- [ ] Pagini legale actualizate: termeni, confidențialitate (GDPR), cookie-uri, link ANPC + SOL în footer. Confidențialitate: pașii concreți de ștergere a contului (B74 — cerut de Meta pentru aplicația Facebook; textul trebuie gata înainte de CE_FACE pasul 11).
- [ ] Banner cookie-uri cu **Consent Mode v2** (necesar pentru Google Ads și Meta Pixel în UE).
- [ ] Facturare: factură pentru fiecare plată (serviciu de facturare sau manual la început). Green Pheonix e neplătitoare de TVA.
- [ ] Descărcarea facturii (B26): azi `factura_download` cade în tăcere pe HTML (`xhtml2pdf` lipsă) — înlocuit cu factura reală din serviciul de facturare.

---

## S10 · 18–25 ian · Pregătire lansare

- [ ] QA complet pe mobil (iOS Safari, Android Chrome) și desktop.
- [ ] Analytics + evenimente: înscriere, onboarding complet, publicare, plată, galerie cumpărată.
- [ ] Google Ads (Search, termeni cu intenție) + Meta (logodiți) pregătite, buget test 1.000–1.500 lei/lună.
- [ ] Monitorizare: Sentry alerte, uptime check, backup verificat.
- [ ] CSP trecut din report-only pe **enforce** (`CONTENT_SECURITY_POLICY`), după ce raportările din staging/beta sunt curate (B40).
- [ ] Checklist lansare: `check --deploy` curat, DEBUG=False, secrete rotite, Stripe live.

## 🚀 26 ianuarie 2027 — LANSARE

---

## Ținte business (după lansare)

| Data | Nunți plătite cumulat | Prag de alarmă |
|---|---|---|
| 31 martie 2027 | 80 | **sub 40 → schimbi canalul sau oferta imediat** |
| 31 august 2027 | 170 | |
| ianuarie 2028 | 240 | |

Metrici urmărite săptămânal: înscrieri, % onboarding complet, % publicare (gratuit → plătit), venit mediu/client, % galerie, cost achiziție pe canal.

---

## După lansare (NU înainte)

- Aplicație nativă (Capacitor) — doar dacă datele o justifică.
- Reactivare funcții ascunse (playlist, sondaje, wishlist, eCard etc.) după cerere reală.
- Dar digital — doar după consultare cu contabilul.
- Program recomandări („adu un cuplu”) + comision fotografi/locații.
- Login prin link magic pentru nași/colaboratori.
- Subdomenii per eveniment (`ana-ion.fioriuniti.ro`).
- Template-uri botez/majorat/aniversare în marketing.
- +1 șablon nou de invitație la fiecare 2 săptămâni.
- Export PDF/JPG al invitației, generat din șabloanele noi (la lansare exportul e ascuns cu feature flag — B13).
- Prelungirea plătită a păstrării galeriei peste 12 luni de la nuntă.
