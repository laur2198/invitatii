# Ce face Laurențiu — conturi, chei, DNS (în ordine)

Codul nu creează nimic în cloud. Tot ce e mai jos îl creezi tu, în ordinea asta (fiecare pas îl folosește pe
cel dinainte). Fiecare cheie sau parolă merge **în password manager** și, pe server, în
`/srv/fioriuniti/<instanta>/.env` (`600`). Nu le pune niciodată în git, în chat sau în email.
`.env.example` din repo arată toate variabilele.

Notația `→ .env: NUME` înseamnă variabila în care pui valoarea. Staging are valori separate peste tot: altă
bază, alt Redis DB, alte bucket-uri, chei Stripe de test, alt widget Turnstile.

---

## 1. Password manager

Ai nevoie de unul (Bitwarden, 1Password). Creezi o colecție „Fiori Uniti — producție” și una „— staging”. Tot
ce urmează se salvează acolo. **Activează 2FA pe password manager și pe fiecare cont de mai jos.**

## 2. Hetzner Cloud — serverul

1. Pe calculatorul tău, generezi o cheie SSH: `ssh-keygen -t ed25519 -C "laurentiu@fioriuniti"`. Cheia privată
   rămâne pe calculator, cu parolă.
2. Hetzner Cloud: proiect „fioriuniti” → **Add Server**:
   - locația: Falkenstein sau Nuremberg (UE, GDPR);
   - imaginea: **Ubuntu 24.04**;
   - tipul: **CX22** (2 vCPU, 4 GB RAM) e suficient pentru lansare; **CX32** dacă vrei rezervă;
   - SSH key: cea de la punctul 1, fără parolă de root;
   - **Backups: ON** (+20%): o copie a întregului server, peste backup-ul bazei.
3. Notezi IPv4 și IPv6.
4. Setup-ul serverului e în `deploy/VPS-SETUP.md`. Îl faci după pasul 9 de aici.

## 3. Domeniul → Cloudflare

1. Creezi cont Cloudflare (plan Free) și adaugi site-ul `fioriuniti.ro`.
2. La registrar, schimbi **nameserverele** cu cele două date de Cloudflare. Propagarea durează câteva ore.
3. **SSL/TLS** → Overview: **Full (strict)**. Edge Certificates:
   - Always Use HTTPS: ON;
   - Minimum TLS: 1.2;
   - HSTS: lasă oprit (îl trimite Django; preload doar după câteva săptămâni fără probleme).
4. **SSL/TLS → Origin Server → Create Certificate**: RSA, hostnames `fioriuniti.ro` și `*.fioriuniti.ro`,
   valabilitate 15 ani.
   - Salvezi certificatul și cheia privată în password manager.
   - Pe server ajung în `/etc/ssl/cloudflare/` (VPS-SETUP, pasul 10).
5. **DNS** (toate cu proxy **portocaliu**, în afară de cele de email):

   | Tip | Nume | Valoare | Proxy |
   |---|---|---|---|
   | A | `fioriuniti.ro` | IPv4 Hetzner | ✅ |
   | AAAA | `fioriuniti.ro` | IPv6 Hetzner | ✅ |
   | A | `www` | IPv4 Hetzner | ✅ |
   | A | `staging` | IPv4 Hetzner | ✅ |
   | CNAME | `media` | (îl creează R2 la pasul 4) | ✅ |
   | CNAME | `media-staging` | (îl creează R2 la pasul 4) | ✅ |

## 4. Cloudflare R2 — fișierele

1. Activezi R2 și notezi **Account ID** → `.env: R2_ACCOUNT_ID`.
2. Creezi bucket-urile (locație: EU / „Automatic” în UE):

   | Bucket | Ce conține | Acces public |
   |---|---|---|
   | `fiori-public` | pozele invitațiilor, OG | domeniu: **`media.fioriuniti.ro`** |
   | `fiori-privat` | galerie, chitanțe, avatare | **niciunul** (URL-uri semnate, 1h) |
   | `fiori-staging-public` | idem, staging | domeniu: `media-staging.fioriuniti.ro` |
   | `fiori-staging-privat` | idem, staging | niciunul |
   | `fiori-backup` | backup-urile bazei (criptate) | niciunul |

3. Pe `fiori-public` deschizi Settings → **Custom Domains** → `media.fioriuniti.ro` (Cloudflare creează DNS-ul).
   Idem pentru `media-staging.fioriuniti.ro` pe bucket-ul de staging. **Nu** activa `r2.dev`.
4. Pe `fiori-backup` deschizi Settings → **Object lifecycle rules**:
   - ștergere după **30 de zile**: plasă de siguranță; scriptul păstrează oricum 14;
   - abort incomplete multipart uploads după 1 zi.
5. Pe `fiori-privat` (galeria urcă din browser **direct** în bucket, fără să treacă prin server — S8):
   - Settings → **CORS Policy** → Add CORS policy, exact asta (`ETag` e obligatoriu: fără el, clipurile mari,
     urcate pe bucăți, nu se pot finaliza):

     ```json
     [
       {
         "AllowedOrigins": ["https://fioriuniti.ro"],
         "AllowedMethods": ["PUT"],
         "AllowedHeaders": ["content-type"],
         "ExposeHeaders": ["ETag"],
         "MaxAgeSeconds": 3600
       }
     ]
     ```

     Pe `fiori-staging-privat`: la fel, cu `"AllowedOrigins": ["https://staging.fioriuniti.ro"]`. Dacă site-ul ajunge
     să fie servit și pe `www.fioriuniti.ro` (nu doar redirect), adaugi și originea aceea.
   - Settings → **Object lifecycle rules** → doar **„Abort incomplete multipart uploads” după 1 zi** (un clip
     abandonat la jumătate nu mai ocupă spațiu). **Fără** regulă de ștergere a obiectelor pe acest bucket: aici stau și
     chitanțele și avatarele; galeria se șterge din aplicație, după 12 luni, cu remindere (`pastrare_galerie`).
   - Idem pe `fiori-staging-privat`.
6. **R2 → Manage API Tokens**. Creezi trei tokenuri, fiecare limitat la bucket-urile lui:

   | Token | Permisiune | Bucket-uri | → .env |
   |---|---|---|---|
   | `fiori-app-prod` | Object Read & Write | `fiori-public`, `fiori-privat` | prod: `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY` |
   | `fiori-app-staging` | Object Read & Write | `fiori-staging-*` | staging: aceleași nume |
   | `fiori-backup` | Object Read & Write | `fiori-backup` | ambele: `BACKUP_R2_ACCESS_KEY_ID`, `BACKUP_R2_SECRET_ACCESS_KEY` |

   - `.env` prod: `R2_BUCKET_PUBLIC=fiori-public`, `R2_BUCKET_PRIVAT=fiori-privat`, `BACKUP_R2_BUCKET=fiori-backup`.
   - `.env` staging: `R2_BUCKET_PUBLIC=fiori-staging-public`, `R2_BUCKET_PRIVAT=fiori-staging-privat`,
     `R2_DOMENIU_PUBLIC=media-staging.fioriuniti.ro`.

## 5. Cloudflare — Turnstile și Email Routing

1. **Turnstile → Add widget**:
   - „Fiori Uniti”, mod **Managed**, hostname `fioriuniti.ro` → `.env` prod: `TURNSTILE_SITE_KEY`,
     `TURNSTILE_SECRET_KEY`;
   - al doilea widget, „Fiori Uniti staging”, hostname `staging.fioriuniti.ro` → `.env` staging.
2. **Email → Email Routing**, pentru primirea mesajelor (Brevo doar trimite):
   - activezi; Cloudflare adaugă singur înregistrările MX;
   - adresa `hello@fioriuniti.ro` → redirecționare spre adresa ta personală;
   - asta e adresa de contact afișată pe site și cea din `.env: ADMINS=Laurențiu:hello@fioriuniti.ro`.

## 6. Brevo — trimiterea emailurilor

1. Creezi cont Brevo. Senders, Domains & Dedicated IPs → **Domains → Add a domain**: `fioriuniti.ro`.
2. Brevo îți dă **valorile exacte** ale înregistrărilor; le copiezi în Cloudflare DNS, toate cu proxy **gri**
   („DNS only”):

   | Tip | Nume | Valoare |
   |---|---|---|
   | TXT | `fioriuniti.ro` | `brevo-code:…` (codul de verificare dat de Brevo) |
   | CNAME | `brevo1._domainkey` | valoarea dată de Brevo (DKIM 1) |
   | CNAME | `brevo2._domainkey` | valoarea dată de Brevo (DKIM 2) |
   | TXT | `fioriuniti.ro` | **SPF, o singură înregistrare pentru tot domeniul:** `v=spf1 include:spf.brevo.com include:_spf.mx.cloudflare.net ~all` |
   | TXT | `_dmarc` | `v=DMARC1; p=none; rua=mailto:hello@fioriuniti.ro; fo=1; adkim=r; aspf=r` |

   Pe SPF și DMARC:
   - SPF: dacă Email Routing a creat deja un TXT SPF, îl **înlocuiești** cu cel de mai sus. Două înregistrări
     SPF invalidează SPF-ul.
   - Dacă Brevo îți afișează altă valoare `include:`, folosești valoarea din Brevo.
   - DMARC: după 2–4 săptămâni fără probleme în rapoarte, treci la `p=quarantine`.
3. În Brevo apeși **Authenticate**, până apar toate bifate.
4. SMTP & API → **SMTP** → generezi o **SMTP key**:
   - `EMAIL_HOST_USER` = login-ul SMTP afișat de Brevo;
   - `EMAIL_HOST_PASSWORD` = cheia;
   - `DEFAULT_FROM_EMAIL=Fiori Uniti <noreply@fioriuniti.ro>`.

## 7. Sentry — erorile

1. Cont Sentry pe regiunea **EU** (`de.sentry.io`), proiect „Django” → **DSN** → `.env: SENTRY_DSN` (același
   DSN pentru prod și staging; mediile le separă codul).
2. Project Settings → Security & Privacy: **Data Scrubber ON**, „Use Default Scrubbers” ON, „Prevent Storing of
   IP Addresses” ON. Codul trimite oricum fără date personale; asta e a doua plasă.
3. Alerts: un email la „A new issue is created”.

## 8. Stripe — plățile

1. Cont Stripe pentru Green Pheonix Concept SRL: țara România, moneda RON, activat cu datele firmei.
2. Developers → API keys:
   - pe **staging** folosești cheile de **test**: `STRIPE_PUBLIC_KEY=pk_test_…`, `STRIPE_SECRET_KEY=sk_test_…`;
   - pe prod cheile **live**, doar când lansezi.
3. Developers → **Webhooks → Add endpoint** (unul pe mediu):
   - prod: `https://fioriuniti.ro/stripe/webhook/`;
   - staging, în modul test: `https://staging.fioriuniti.ro/stripe/webhook/` (e exceptat de la parola de
     staging);
   - eveniment: **`checkout.session.completed`**;
   - **Signing secret** → `.env: STRIPE_WEBHOOK_SECRET`. Fără el, webhook-ul refuză orice (B65).

## 9. GitHub — deploy key pentru server

După VPS-SETUP pasul 2, pe server:

```bash
sudo -u fiori ssh-keygen -t ed25519 -N "" -f /srv/fioriuniti/.ssh/id_ed25519 -C "vps-fioriuniti"
sudo cat /srv/fioriuniti/.ssh/id_ed25519.pub
```

În GitHub `laur2198/invitatii`, Settings → **Deploy keys → Add**: lipești cheia publică, **fără** „Allow write
access”. Serverul poate doar să citească repo-ul.

## 10. Google — login cu Google

1. Google Cloud Console → proiect nou „Fiori Uniti” → **OAuth consent screen**:
   - External; nume „Fiori Uniti”;
   - email de suport `hello@fioriuniti.ro`;
   - domeniu autorizat `fioriuniti.ro`;
   - Privacy policy `https://fioriuniti.ro/confidentialitate/`, Terms `https://fioriuniti.ro/termeni/`;
   - scopes: `openid`, `email`, `profile`;
   - la final, **Publish app** (altfel merge doar pentru „test users”).
2. **Credentials → Create OAuth client ID → Web application**:
   - Authorized JavaScript origins: `https://fioriuniti.ro`, `https://staging.fioriuniti.ro`;
   - **Authorized redirect URIs**, exact, cu `/` la final:
     - `https://fioriuniti.ro/social/google/login/callback/`
     - `https://staging.fioriuniti.ro/social/google/login/callback/`
   - Client ID / Secret → `.env: GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`.

## 11. Facebook — login cu Facebook

Îl faci după ce paginile de confidențialitate sunt online, pe staging sau prod: Meta le verifică.

1. developers.facebook.com → **Create App** → „Authenticate and request data from users with Facebook Login”.
2. Settings → Basic:
   - App domains: `fioriuniti.ro`;
   - Privacy Policy URL: `https://fioriuniti.ro/confidentialitate/`;
   - Terms: `https://fioriuniti.ro/termeni/`;
   - **User data deletion → Data deletion instructions URL**: `https://fioriuniti.ro/confidentialitate/`. Pagina
     trebuie să explice ștergerea: „Cont → Setări → Șterge contul”. **Verifică textul paginii înainte.**
3. Facebook Login → Settings → **Valid OAuth Redirect URIs**, exact:
   - `https://fioriuniti.ro/social/facebook/login/callback/`
   - `https://staging.fioriuniti.ro/social/facebook/login/callback/`
4. Permisiuni: `email`, `public_profile`. Pui aplicația în **Live mode**.
5. App ID / App Secret → `.env: FACEBOOK_APP_ID`, `FACEBOOK_APP_SECRET`.

Conturile Facebook **nu** se unesc automat cu un cont existent la același email (risc de preluare a contului).
Un user care are deja cont se loghează normal, apoi conectează Facebook din „Conturi conectate”.

## 12. Cheile de backup (age) — cheia privată NU stă pe server

Pe **calculatorul tău**, nu pe server:

```bash
age-keygen -o fioriuniti-backup.key      # afișează și cheia publică: age1…
```

1. Copiezi **tot conținutul** lui `fioriuniti-backup.key` într-o notă securizată din password manager
   („Fiori Uniti — cheie backup age”).
2. Faci **o a doua copie offline**, de exemplu pe hârtie sau pe un stick USB în seif. Dacă pierzi accesul la
   password manager, fără cheie backup-urile nu mai pot fi citite de nimeni.
3. Cheia **publică** (`age1…`) → `.env: BACKUP_AGE_DESTINATAR`, pe prod și pe staging.
4. Ștergi fișierul local: `shred -u fioriuniti-backup.key`.

## 13. Serverul, `.env`, primul deploy

1. `deploy/VPS-SETUP.md`, pașii 1–11.
2. Pe fiecare instanță, în `.env`:
   - **`SECRET_KEY`**: nou și diferit pentru prod și staging, generat cu
     `python3 -c "import secrets; print(secrets.token_urlsafe(50))"`;
   - `DATABASE_URL`, `REDIS_URL`, `CELERY_BROKER_URL` (din VPS-SETUP pașii 6–7);
   - **`STAGING_UTILIZATOR`** și **`STAGING_PAROLA`**, doar pe staging: parola cu care tu și testerii intrați
     pe staging;
   - restul valorilor de la pașii 4–12.
3. Deploy întâi pe **staging**: `sudo /srv/fioriuniti/staging/app/deploy/deploy.sh staging main`.

## 14. Testul de restaurare — OBLIGATORIU înainte de lansare

Faci asta cu cheia luată din password manager. Dacă testul nu reușește, nu lansezi.

1. Rulezi un backup manual și verifici că apare în R2:
   `sudo systemctl start fioriuniti-backup@prod.service` (VPS-SETUP pasul 12).
2. Pe server, copiezi cheia din password manager: `nano /dev/shm/cheie-age.txt`.
3. Rulezi restaurarea: `sudo /srv/fioriuniti/prod/app/deploy/backup/restaurare.sh prod ultimul /dev/shm/cheie-age.txt`.
4. Verifici numărătorile afișate (migrații, invitații, utilizatori) față de baza reală.
5. Ștergi baza de test: `sudo -u postgres dropdb fioriuniti_prod_restaurare_<data>`.
6. Treci data testului în `CREIER.md` → „Decizii luate”.

## 15. Verificare pe staging (înainte de prod)

| ✔ | Ce verifici | Cum |
|---|---|---|
| ☐ | Parola staging + noindex | `staging.fioriuniti.ro` cere parola; `curl -sI` arată `X-Robots-Tag: noindex` |
| ☐ | HTTPS fără buclă (B24) | site-ul se deschide; în DevTools nu apar redirecturi repetate |
| ☐ | IP-ul real (B25) | 11 parole greșite → „Prea multe încercări”; de pe telefon (alt IP) login-ul merge |
| ☐ | Înregistrare + Turnstile | widget-ul apare; contul se creează |
| ☐ | Emailuri (Brevo) | bun venit + confirmare: ajung în Inbox, nu în Spam; în „Show original”: `SPF: PASS`, `DKIM: PASS`, `DMARC: PASS` |
| ☐ | Link de confirmare | duce la `https://staging.fioriuniti.ro/…`, nu la `example.com` (B69) |
| ☐ | Resetare parolă | linkul din email duce la staging și funcționează |
| ☐ | Google login | cont nou; apoi, cu același email, se leagă de contul existent |
| ☐ | Facebook login | cont nou; cu email existent NU se unește automat |
| ☐ | RSVP pe o invitație | cu Turnstile; organizatorul primește email |
| ☐ | Galerie | upload de la invitat → în `fiori-staging-privat`; URL-ul pozei are `X-Amz-Signature` și expiră |
| ☐ | Galerie, upload direct (CORS) | de pe telefon: o poză și un clip de ≥ 30 MB; în DevTools → Network apar PUT-uri spre `<account>.r2.cloudflarestorage.com` (clipul: mai multe), fără erori CORS în consolă; ambele apar în galerie după câteva secunde |
| ☐ | Păstrarea galeriei | `manage.py pastrare_galerie --dry-run` rulează fără erori; `journalctl -u fioriuniti-beat@staging` arată `core.tasks.pastrare_galerie` zilnic |
| ☐ | Previzualizare WhatsApp / Facebook | linkul invitației arată coperta (de pe `media-staging.fioriuniti.ro`); Facebook Sharing Debugger |
| ☐ | Plată Stripe (test) | card `4242 4242 4242 4242` → plata apare „Plătit”, bonul vine pe email (webhook) |
| ☐ | Contact | mesajul ajunge la `hello@fioriuniti.ro` (B70, B73) |
| ☐ | Sentry | `manage.py shell -c "import sentry_sdk; sentry_sdk.capture_message('test staging')"` → apare în Sentry, environment `staging` |
| ☐ | Celery | `journalctl -u fioriuniti-worker@staging` arată task-urile de email |
| ☐ | Backup | `fioriuniti-backup@staging.timer` a rulat; fișierul e în `fiori-backup/postgres/staging/` |
| ☐ | Monitorizare | UptimeRobot (gratuit): `https://fioriuniti.ro/healthz/`, la 5 minute, alertă pe email |
| ☐ | CSP | `grep "CSP încălcare" logs/general.log` — notează ce apare (lista pentru S10) |

Abia după toate bifele: deploy pe prod (`deploy.sh prod`), cu cheile Stripe live.
