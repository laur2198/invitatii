# CLAUDE.md — fioriuniti.ro

Acest fișier e citit de Claude Code la fiecare sesiune. Regulile de aici au prioritate față de orice alt document din repo.

## Ce este proiectul

**Fiori Uniti** (fioriuniti.ro) — platformă B2C de organizare a nunții pentru miri din România: invitație digitală + mini-site + RSVP, invitați și grupuri, buget, checklist, plan de mese, desfășurător, galerie foto/video cu upload de la invitați, colaboratori (nași, părinți, planner).

- Firmă: Green Pheonix Concept SRL (neplătitoare de TVA).
- **Lansare: luni, 26 ianuarie 2027.** Data e fixă. Scope-ul se taie, data nu se mută.
- Ținta pe 12 luni de la lansare: ~240 de nunți plătite (≈12.000 € profit).
- Planul de lucru: `FIORIUNITI_LAUNCH_PLAN.md`. `FIORIUNITI_MASTER_PLAN.md` e doar arhivă istorică — nu adăuga funcționalități din el fără aprobare.

## Stack

- Django 5.2, template-uri randate pe server, Alpine.js pentru interactivitate. **Fără SPA, fără React/Next.js.**
- PostgreSQL în producție (SQLite doar local), Redis + Celery pentru task-uri asincrone și cron.
- Media pe Cloudflare R2 (S3-compatibil, prin `django-storages` + `boto3`).
- Stripe (RON) pentru plăți, Brevo (SMTP) pentru email, django-allauth pentru Google/Facebook.
- Hosting: VPS Hetzner (Ubuntu) cu gunicorn + nginx, în spatele Cloudflare (DNS, SSL, CDN, Turnstile).
- Scripturi de deploy de referință: repo-ul `coridoo/deploy/` (de adaptat, nu de copiat orbește).

## REGULA DE BAZĂ: verificare de bug-uri și erori la fiecare modificare

La **fiecare** task de cod, nu doar la cele de debugging:

1. **Citește înainte să scrii.** Citește complet fișierele pe care le modifici și pe cele de care depind direct (view → form → model → template → URL).
2. **Verifică tot ce ai citit, nu doar ce ți s-a cerut — inclusiv bug-uri și erori care n-au legătură cu task-ul curent.** Dacă lucrezi la buget și vezi un bug în codul de galerie din același fișier, îl raportezi. În fiecare fișier citit caută activ:
   - erori care ar da 500: importuri lipsă, pachete care nu sunt în `requirements.txt`, câmpuri inexistente, template-uri lipsă, sintaxă greșită în template-uri;
   - bug-uri de logică: permisiuni (un user poate accesa datele altui user?), cazuri limită (listă goală, `None`, dată în trecut), date pierdute la ștergere;
   - probleme de securitate: lipsă `@login_required`, lipsă verificare de owner, CSRF dezactivat, date personale expuse în pagini publice, secrete în cod;
   - nepotriviri între cod și baza de date (migrații lipsă, fixture-uri neactualizate).
3. **Raportează la finalul fiecărui task**, separat de ce ai implementat:
   - `Bug-uri reparate` — ce ai găsit și reparat (doar dacă e în scope-ul task-ului sau e mic și sigur);
   - `Bug-uri găsite, nereparate` — fișier:linie, ce se întâmplă, cât de grav (🔴 blochează clienții / 🟡 important / 🟢 minor). Nu le repara fără aprobare dacă ies din scope.
4. **Dovadă, nu presupunere.** Înainte să spui „gata”, rulează: `python manage.py check`, `python manage.py makemigrations --check --dry-run`, testele (`python manage.py test`) și, pentru pagini modificate, un request real (test client sau runserver) care întoarce 200. Dacă ceva nu poate fi verificat, spune explicit ce și de ce.
5. **Niciun task nu e gata dacă lasă în urmă un 500** pe o pagină pe care ai atins-o.

## FIȘIERUL CREIER: `CREIER.md` — actualizat la FIECARE task

`CREIER.md` e memoria proiectului: ce e stricat, ce e cod mort, ce s-a reparat. Îl citești la începutul fiecărei sesiuni și îl actualizezi pe parcurs, nu doar la final.

1. **La începutul sesiunii:** citește `CREIER.md` ca să știi ce probleme sunt deja cunoscute.
2. **Când găsești o problemă** (bug, eroare, risc de securitate) — oriunde, chiar fără legătură cu task-ul — o adaugi imediat în secțiunea „Probleme deschise”, cu ID, fișier:linie, descriere, gravitate.
3. **Cod mort** = cod la care nu ajunge nimic: funcții/view-uri fără URL și fără apel, importuri nefolosite, template-uri/CSS/JS nereferite, fișiere orfane, migrații de date pentru modele inexistente. Când îl găsești:
   - îl notezi în „Cod mort” cu dovada (ex: `grep` fără rezultate, nicio rută);
   - **îl ștergi** într-un commit separat (`chore: șterge cod mort — <ce>`), după ce rulezi testele și smoke test-ul;
   - îl marchezi `[x] șters` cu hash-ul commit-ului.
   - **Atenție:** funcțiile ascunse cu feature flags NU sunt cod mort. Nu le șterge.
4. **Pas cu pas:** când lucrezi pe un task, îl împarți în pași în secțiunea „În lucru”, iar fiecare pas terminat îl marchezi `[x]` imediat (nu la final, în bloc). Un pas e `[x]` doar după verificarea de la punctul 4 de mai sus.
5. **Când repari o problemă:** o muți din „Probleme deschise” în „Rezolvate”, cu data și hash-ul commit-ului.
6. Bifezi și task-ul corespunzător în `FIORIUNITI_LAUNCH_PLAN.md`.

## HARTA PROIECTULUI: `MAPA.md`

`MAPA.md` e harta site-ului: pentru fiecare funcționalitate, ce rute are și, pentru fiecare rută, view-ul (fișier:linie), template-urile, modelele folosite, formularele, serviciile și fișierele CSS/JS. Plus harta template-urilor (extends/include/static) și a modelelor (relații FK/M2M, cu `on_delete`).

- **Citește `MAPA.md` înainte să cauți prin cod.** Te duce direct la fișierele relevante pentru un task, fără să scanezi tot proiectul.
- **Se generează automat**, nu se scrie de mână: `python manage.py genereaza_mapa` (comandă în `core/management/commands/genereaza_mapa.py`). Tabelele nu se editează manual; doar secțiunea „Note” de la final e scrisă de mână.
- **Regenerează după fiecare task** care adaugă, mută, redenumește sau șterge rute, view-uri, template-uri, modele sau fișiere statice, și commit-uie `MAPA.md` în același commit cu schimbarea.
- Comanda semnalează: template-uri referite care nu există, template-uri cu erori de sintaxă, rute fără nume, view-uri fără rută, template-uri și fișiere statice nereferite (candidați de cod mort → `CREIER.md`), fișiere peste limita de linii.

**Faza 1 — construire** (până la „MAPA: GATA”, notat cu data în `CREIER.md` → „Decizii luate”): generatorul se lucrează cât e nevoie, până când mapa acoperă toate rutele, view-urile, template-urile, modelele și fișierele statice, nu are fals-pozitive cunoscute, două rulări la rând dau exact același rezultat și 5 rute din zone diferite au fost verificate cap-coadă cu codul real.

**Faza 2 — întreținere** (după „MAPA: GATA”): harta nu se mai reconstruiește de la zero. După fiecare task care atinge rute, view-uri, template-uri, modele sau fișiere statice:
1. rulezi `python manage.py genereaza_mapa`;
2. verifici în `git diff MAPA.md` că s-au schimbat doar intrările legate de ce ai modificat — dacă se schimbă și altceva, te oprești și raportezi;
3. pui `MAPA.md` în același commit cu schimbarea;
4. în raport scrii o singură linie: „MAPA: +X / −Y intrări (ce anume)”.
Generatorul se modifică în faza 2 doar dacă e stricat, și se raportează.

## STRUCTURA CODULUI: fiecare funcționalitate în fișierele ei

Nu vrem fișiere lungi. Fiecare funcționalitate (invitație, RSVP, invitați, buget, checklist, mese, desfășurător, galerie, colaboratori, plăți, cont, notificări, suport, blog etc.) are fișierele ei, separate pe fiecare strat:

```
core/
  models/<functionalitate>.py      # __init__.py re-exportă modelele
  views/<functionalitate>/          # pachet dacă depășește limita (ex: galerie/public.py, moderare.py, upload.py, export.py)
  urls/<functionalitate>.py         # incluse din core/urls/__init__.py
  forms/<functionalitate>.py
  services/<functionalitate>.py     # logica de business (ex: services/pachete.py pentru limitele planurilor)
  templates/<functionalitate>/      # pagina + partials/ pentru bucățile reutilizabile
  static/<functionalitate>/         # <functionalitate>.css și <functionalitate>.js
  tests/test_<functionalitate>.py
proiect/settings/base.py, dev.py, prod.py
```

**Limite:**
- Fișier Python: maxim ~300 de linii. Peste → îl spargi pe sub-responsabilități.
- Template HTML: maxim ~250 de linii. Secțiunile repetitive sau mari merg în `partials/`.
- CSS și JS: în fișiere separate pe funcționalitate, nu inline în template (excepție: bucăți sub ~20 de linii, cu nonce CSP).
- Template-urile noi și cele refăcute nu folosesc handlere inline (`onclick=`, `onchange=`, `onsubmit=` etc.) — doar `addEventListener` în fișierele JS (altfel CSP-ul le blochează).
- O funcție/view: maxim ~50 de linii. Logica de business merge în `services/`, nu în view.

**Cum aplici:**
- Rămânem pe o singură aplicație Django (`core`) cu pachete pe funcționalitate. **Nu** muta modele în aplicații Django noi: schimbă `app_label`, numele tabelelor și migrațiile — risc mare, zero beneficiu pentru clienți.
- Spargerea unui fișier e un commit separat, **doar mutare fără schimbare de comportament** (`refactor: sparge <fișier> pe funcționalități`). Rulezi smoke test-ul și testele înainte și după — rezultatele trebuie să fie identice.
- Fișierele Python mari se sparg în S1. Template-urile și CSS-ul mari se sparg când sunt refăcute la redesign (S3–S8), nu separat.
- Orice fișier nou respectă structura de mai sus. Orice fișier pe care îl atingi și depășește limita îl notezi în `CREIER.md` (secțiunea „Fișiere de spart”).

## Reguli de lucru

- **Un task = un commit** cu mesaj clar în română. Nu face push pe `main` fără aprobare; lucrează pe branch-ul săptămânii (`s1-fundatie`, `s2-infra` etc.).
- **Nu rescrie niciodată istoria deja împinsă** (fără amend/rebase/force push pe commit-uri publicate). Corecțiile se fac în commit-uri noi.
- **Nu adăuga funcționalități în afara planului.** Dacă îți vine o idee, scrie-o în secțiunea „După lansare” din plan și continuă.
- **Nu șterge funcționalități existente.** Cele scoase din MVP se ascund cu feature flags (`core/features.py`), codul rămâne. (Excepție: codul mort — vezi `CREIER.md` — se șterge.)
- **Funcții ascunse la lansare (flag OFF):** playlist, sondaje, wishlist, eCard, etichete, transport & cazare, statistici extinse, dar digital, template-urile de botez/majorat/aniversare.
- **Dependențe:** orice pachet nou intră imediat în `requirements.txt`, cu versiune fixă.
- **Secrete:** doar în `.env`, niciodată în cod sau în commit. `.env.example` se actualizează cu fiecare variabilă nouă.
- **Migrații:** fiecare schimbare de model are migrație; nu edita migrații deja aplicate.
- **Date personale (GDPR):** paginile publice de invitație, RSVP și galerie au `noindex`. Nu loga emailuri sau date de invitați în clar.
- **Plăți:** nu șterge niciodată înregistrări `Purchase` (obligație fiscală). La ștergerea contului: anonimizare, nu ștergere în cascadă.
- **Limba:** interfața, mesajele de eroare și commit-urile în română, cu diacritice corecte.
- **Accesibilitate:** RSVP-ul și mini-site-ul trebuie să poată fi folosite de oricine de pe telefon (text minim 16px, butoane minim 44px, contrast WCAG AA).

## Prețuri (sursa de adevăr)

Principiul: **folosirea e gratuită, rezultatul e plătit.** Drepturile țin de invitație (pachetul cumpărat pentru ea), nu de user — se aplică și colaboratorilor.

| Pachet | Preț | Ce include |
|---|---|---|
| Gratuit | 0 lei | Organizare: buget, checklist, desfășurător, invitați/grupuri, plan de mese (editare completă) + editor invitație cu preview. **Nu se poate publica invitația.** |
| Esențial | 179 lei | Tot din Gratuit + invitație publicată, RSVP |
| Complet | 299 lei | + colaboratori (nași, părinți, planner), toate exporturile (PDF plan de mese, buget CSV/PDF, RSVP CSV) — pachetul principal |
| Premium | 449 lei | + șabloane premium, fără branding, galerie inclusă (50 GB) |
| Galerie (add-on) | 199 lei | **Doar pentru Esențial**, 50 GB. Pentru Complet se oferă în loc „Upgrade la Premium — 150 lei, include galeria” (Complet + Galerie = 498 lei > Premium 449) |

- Exportul datelor contului (GDPR) e gratuit pentru toată lumea.
- **Upgrade:** se plătește diferența dintre prețul pachetului țintă și tot ce s-a plătit deja pentru invitație (pachet + add-on). Dacă suma plătită ≥ prețul țintă, upgrade-ul e gratuit.
- **Pachetele se diferențiază prin funcții, nu prin numărul de invitați.** Toate (inclusiv Gratuit) au același plafon anti-abuz: 1000 de invitați confirmați per invitație — strict și la adăugarea manuală, și la RSVP (invitatul vede „Lista de confirmări a acestei invitații e completă. Contactați direct mirii.”, organizatorul e anunțat). Refuzurile și „poate” nu sunt afectate.

Limitele pachetelor trebuie **aplicate în cod**, nu doar declarate în model.

## Comenzi utile

```bash
python manage.py check
python manage.py check --deploy
python manage.py makemigrations --check --dry-run
python manage.py test
python manage.py collectstatic --noinput   # trebuie să treacă fără erori
```
