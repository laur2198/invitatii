# FIORIUNITI.RO — MASTER DEVELOPMENT PLAN
> **Versiune:** 1.0 | **Data:** Martie 2026
> **Stack:** Django · PostgreSQL · HTML/CSS/JS · Stripe · SendGrid
> **Design System:** "The Digital Atelier" — High-End Editorial
> **Obiectiv 2026:** Lansare galerie foto ca produs principal · Primii 100 clienți plătitori

---

## 📌 CUM FOLOSEȘTI ACEST DOCUMENT

La fiecare conversație nouă cu Claude, menționează:
> *"Am fișierul FIORIUNITI_MASTER_PLAN.md — consultă-l înainte să lucrăm."*

Actualizează statusul funcționalităților după implementare:
- `[ ]` — Neînceput
- `[~]` — În progres
- `[x]` — Complet
- `[!]` — Blocat / problemă

---

## 🎨 DESIGN SYSTEM — "THE EDITORIAL CONSERVATORY"

### Filozofie
Nu construim o aplicație SaaS obișnuită. Construim un **atelier editorial** — o experiență care se simte ca o revistă de lux combinată cu papetărie bespoke. Fiecare pagină transmite că evenimentul utilizatorului este unic și merită tratat cu eleganță.

### Paleta de culori
```css
:root {
  /* Suprafețe — layering ca hârtie fizică */
  --surface:                #fbf9f4;   /* Canvas principal — ivory cald */
  --surface-low:            #f5f3ee;   /* Module secundare */
  --surface-mid:            #f0eee9;   /* Grupuri de elemente */
  --surface-high:           #eae8e3;   /* Fundal liste */
  --surface-card:           #ffffff;   /* Carduri flotante */

  /* Tipografie — niciodată negru pur */
  --on-surface:             #1b1c19;   /* Text principal */
  --on-surface-muted:       #5b5c5c;   /* Text secundar */
  --on-surface-faint:       #8a8b87;   /* Placeholder, meta */

  /* Primary — Deep Forest Green */
  --primary:                #172a1e;
  --primary-container:      #2d4033;
  --on-primary:             #ffffff;

  /* Secondary — Muted Olive */
  --secondary:              #566342;
  --secondary-container:    #d7e5bb;
  --on-secondary:           #172a1e;

  /* Stări */
  --error:                  #ba1a1a;
  --warning:                #7d5700;
  --success:                #1a6b3c;

  /* Borduri — Ghost Border rule */
  --outline-variant:        rgba(27, 28, 25, 0.12);
  --outline-ghost:          rgba(27, 28, 25, 0.08);
}
```

### Tipografie
```
Display & Headlines: Noto Serif (Google Fonts)
Body & Labels:       Plus Jakarta Sans (Google Fonts)

Scale:
--display-lg:   3.5rem / line-height 1.1   (Hero headlines)
--display-md:   2.5rem / line-height 1.2   (Page titles)
--headline-lg:  2rem / line-height 1.25    (Section headers)
--headline-md:  1.5rem / line-height 1.3   (Sub-sections)
--body-lg:      1rem / line-height 1.6     (Text principal)
--body-md:      0.875rem / line-height 1.5 (Text secundar)
--label-md:     0.75rem / letter-spacing 0.05rem (Etichete)
--label-sm:     0.6875rem                  (Meta info)
```

### Reguli stricte
```
DO:
+ Whitespace generos — dacă crezi că e suficient, mai adaugă 1rem
+ Asimetrie intenționată — texte offset, suprapuneri ușoare
+ Separare prin culoare, nu prin linii 1px
+ Umbre ultra-difuze: blur 40px, y 10px, rgba(27,28,25,0.06)
+ Corner radius: 0.75rem containere, 0.375rem butoane mici
+ Glassmorphism nav/modals: surface 80% + backdrop-blur 20px

DON'T:
- Niciodată #000000 sau negru pur
- Niciodată borduri solide 1px pentru secțiuni
- Niciodată culori saturate
- Niciodată shadow-uri standard CSS
- Niciodată fonturi generice (Inter, Roboto, Arial)
- Niciodată divider-e între elemente de listă
```

---

## 🗺️ ECOSISTEMUL COMPLET

```
fioriuniti.ro              ← Site marketing (vinde)
        ├── /galerie            ← Landing page produs principal
        ├── /preturi            ← Pachete & pricing
        ├── /modele             ← Catalog template-uri (SEO)
        ├── /blog               ← Articole SEO
        ├── /suport             ← Help Center
        └── /despre             ← Brand story

app.fioriuniti.ro          ← Aplicația (livrează)
        ├── /dashboard          ← Hub principal organizator
        ├── /eveniment/[id]/    ← Management eveniment
        └── /cont/              ← Setări cont & plăți

[slug].fioriuniti.ro       ← Mini-site per eveniment (public)
        ├── /                   ← Hero + countdown
        ├── /confirmare         ← RSVP
        ├── /galerie            ← Upload + galerie publică
        ├── /guestbook          ← Mesaje + urări audio
        └── /detalii            ← Logistică & info
```

---

## 📦 PACHETE & PRICING

| Plan | Preț | Target |
|------|------|--------|
| **Starter** | 0 lei | Lead magnet — branded Fiori Uniti |
| **Esențial** | 79 lei/eveniment | Botezuri, aniversări simple |
| **Complet** | 149 lei/eveniment | Nunți standard — CEL MAI VÂNDUT |
| **Premium** | 249 lei/eveniment | Event planneri profesioniști |

**Upsell flow:** Esențial cumpărat → email automat după eveniment:
*"Vrei să păstrezi amintirile? Activează Galeria cu 79 lei suplimentar."*

---
---

# PLANUL DE DEZVOLTARE — COMPLET

---

## FAZA 0 — FUNDAȚIE UI/UX `[x]` COMPLET
### Săptămânile 1–2 | Prioritate: 🔴 CRITICĂ

> Înainte de orice funcționalitate nouă, refacem interfața de la zero conform Design System-ului.

### 0.1 Design System Implementation `[x]`
- [x] Variabile CSS globale (paleta, tipografie, spacing, shadows)
- [x] Import Noto Serif + Plus Jakarta Sans din Google Fonts
- [x] Componente bază: butoane, inputs, carduri, badges, modals, tooltips
- [x] Paleta "The Editorial Conservatory": forest green #172a1e, ivory #fbf9f4
- [ ] Grid asimetric — nu 12 coloane standard
- [ ] Responsive breakpoints complete: 375 / 768 / 1024 / 1440px
- [ ] Dark mode opțional

### 0.2 Layout Shell — Aplicație (app.) `[x]`
- [x] Sidebar navigation desktop — glassmorphism, Noto Serif logo
- [x] Bottom navigation mobile — 5 iconuri
- [x] Breadcrumb per pagină (block template + CSS)
- [x] Toast notifications — stacked system, `window.toast(msg, type)` global
- [x] Modal system global cu backdrop-blur
- [x] Loading states — skeleton CSS cu shimmer animation
- [x] Empty states cu SVG icon + titlu + descriere (invitații, activitate, colaboratori)

### 0.3 Layout Shell — Mini-site Public `[x]`
- [x] Nav transparentă → solidă la scroll (`_public_nav.html` + `public_shell.css`)
- [x] Footer cu branding Fiori Uniti subtil
- [x] Scroll-reveal staggered via IntersectionObserver (`[data-reveal]`)
- [x] Ascuns în iframe preview editor (`{% if not is_preview %}`)

### 0.4 Onboarding Wizard — Prima utilizare `[x]`
- [x] Overlay wizard 5 pași la prima autentificare
- [x] Posibil de sărit — buton "Sari peste"
- [x] Marcare done via POST `/cont/onboarding/gata/`
- [x] Checklist "Pornit bine": 5 acțiuni recomandate + progress bar în dashboard

---

## FAZA 1 — INVITAȚII `[~]` ÎN PROGRES
### Săptămânile 3–5 | Prioritate: 🔴 CRITICĂ

### 1.1 Template-uri
**Status:** `[~]` (8/30 — nunta×5, botez×2, majorat×1, aniversare×1 | de făcut mai târziu)

**Spec:**
- Minim 30 template-uri la lansare: 10 nuntă / 8 botez / 6 majorat / 4 aniversare / 2 corporate
- Fiecare template = HTML/CSS renderizat în iframe sandbox
- Stocare în DB (Templates model cu alias, categorie, stil, template_url)
- Preview real-time cu debounce 300ms

**Structură JSON template:**
```json
{
  "id": "nunta-001",
  "categorie": "nunta",
  "stiluri": ["romantic", "minimalist"],
  "sectiuni": ["hero", "program", "locatie", "rsvp", "muzica"],
  "culori_default": { "primar": "#c9a96e", "secundar": "#f5f0e8" },
  "fonturi": ["Noto Serif", "DM Sans"],
  "premium": false
}
```

### 1.2 Editor Invitație
**Status:** `[x]` COMPLET

> Decizie produs: customizarea vizuală (culori, fonturi, drag&drop) este înlocuită de varietatea de template-uri.
> Clientul alege templateul potrivit în loc să construiască unul.

- [x] Split view: setări stânga / preview dreapta
- [x] Tabs editor: Cuplu & Text | Media | Nași & Părinți | Locații | RSVP & Setări
- [x] Autosave la 4 secunde (debounced fetch POST)
- [x] Upload foto proprie (hero, cover, portrete)
- [x] Buton "Preview mobil/tableta/desktop" (iframe responsive)
- [x] Preview iframe → URL real al invitației (/inv/<id>/)
- [x] Buton "Schimbă sablon" → /catalog/?inv=<id>
- ~~Color picker / font selector~~ — *eliminat, acoperit prin varietatea template-urilor*
- ~~Drag & drop secțiuni / toggle secțiuni~~ — *eliminat*
- ~~Undo/Redo~~ — *eliminat*

### 1.3 Tipuri export invitație
**Status:** `[x]` COMPLET

- [x] **Link (mini-site)** — `/inv/<slug>/` funcțional, nav public, footer branding
- [x] **JPG pentru WhatsApp** — Playwright Chromium, retina 2x, `/invitatie/<id>/export/jpg/`
- [x] **PDF printabil** — Playwright Chromium, format A5, `/invitatie/<id>/export/pdf/`
- [x] Butoane export în editor (form actions) și în lista de invitații

### 1.4 Protecție & Confidențialitate
**Status:** `[x]` COMPLET

- [x] Protecție cu parolă — hash bcrypt (`make_password`/`check_password`), gate `inv_password.html`, sesiune unlock
- [x] Publică vs. privată — câmp `is_public`, meta `noindex` în `_public_nav.html`
- [x] Dată expirare — câmp `expiry_date`, pagină `inv_expirata.html` cu status 410
- ~~Protecție cu email~~ — eliminat (acoperit de parolă simplă pentru MVP)

### 1.5 Statistici invitație
**Status:** `[x]` COMPLET

- [x] Tracking deschideri — model `InvitatieView` (IP SHA-256, device, timestamp), skip bots/owner
- [x] "Văzut de X ori" în dashboard — `kpis.total_views` + `kpis.views_last_7`
- [x] Pagină dedicată `/invitatie/<id>/statistici/` — filtre 7/14/30/custom
- [x] Grafic bar vizualizări pe zile (Chart.js)
- [x] Heatmap activitate pe ore (0–23)
- [x] Breakdown dispozitive: mobil / desktop / tabletă
- [x] Trend față de perioada anterioară echivalentă
- [x] Vizitatori unici (ip_hash distinct)
- [ ] Notificare la prima deschidere (push/email — Faza viitoare)

### 1.6 Traducere multi-limbă
**Status:** `[ ]`

**Limbi:** RO, EN, DE, IT, FR

- [ ] Selector limbă vizibil pe invitație (colț dreapta-sus)
- [ ] Traducere automată DeepL API + corecție manuală posibilă
- [ ] Toate textele fixe ale template-urilor pre-traduse
- [ ] Organizatorul poate dezactiva limbi specifice

**Model DB:**
```python
class InvitatieTradusa(models.Model):
    invitatie = models.ForeignKey(Invitatie, on_delete=models.CASCADE)
    limba = models.CharField(max_length=5)  # ro, en, de, it, fr
    continut_json = models.JSONField()
    tradus_automat = models.BooleanField(default=True)
    verificat_manual = models.BooleanField(default=False)
```

---

## FAZA 2 — MINI-SITE PER EVENIMENT
### Săptămânile 5–7 | Prioritate: 🔴 CRITICĂ

### 2.1 Subdomain & Slug
**Status:** `[~]`

- [x] Generare automată slug din prenume (JS în editor, diacritice eliminate)
- [x] Preview URL live în editor: `fioriuniti.ro/<slug>`
- [ ] Slug editabil o singură dată (lock după prima publicare) — Faza viitoare
- [ ] Configurare DNS wildcard `*.fioriuniti.ro` — infrastructură, la lansare
- [ ] SSL automat per subdomain — infrastructură, la lansare

### 2.2 Pagini mini-site
**Status:** `[x]` (invitația = mini-site complet la `/inv/<slug>/`)

- [x] Hero cu foto cover, titlu Noto Serif, dată + locație
- [x] Countdown live animat (bar fix jos, pre/azi/post eveniment)
- [x] CTA "Confirmă prezența" → `/inv/<slug>/confirmare/`
- [x] Program cu timeline locații + ore
- [x] Nași + Părinți
- [x] RSVP form integrat

### 2.3 Customizare mini-site
**Status:** `[x]` COMPLET

- [x] Meta tags OG + Twitter Card în `<head>` al fiecărui template
- [x] `canonical` URL per invitație
- [x] Google Maps embed auto-injectat pe orice link Maps din template (`_public_nav.html` JS)
- ~~Culori/fonturi custom~~ — eliminat
- ~~Drag & drop secțiuni~~ — eliminat
- [ ] Upload video cover — Faza 4+

### 2.4 Countdown live
**Status:** `[x]` COMPLET

- [x] Pre-eveniment: "Mai sunt X zile : HH : MM : SS"
- [x] În ziua: "Evenimentul are loc ASTĂZI 🎉"
- [x] Post-eveniment: "Au trecut X zile de la eveniment 🥂"
- [x] Bar fix jos, forest green semi-transparent, vizibil pe toate template-urile

---

## FAZA 3 — RSVP & GESTIONARE INVITAȚI
### Săptămânile 7–9 | Prioritate: 🔴 CRITICĂ

### 3.1 Formular RSVP
**Status:** `[x]` COMPLET (câmpuri custom — eliminat din scope)

**Câmpuri standard:**
- [x] Prenume + Nume (required)
- [x] Email (opțional)
- [x] Răspuns: Da, vin / Poate vin / Nu pot veni (3-way)
- [x] Număr persoane (1–10)
- [x] Preferințe meniu: Standard / Vegetarian / Vegan / Fără gluten
- [x] Alergii (text liber)
- [x] Mesaj personal pentru organizator

~~Câmpuri custom~~ — eliminat din scope (templates pre-made elimină nevoia

**UX formular:**
- [x] Wizard step-by-step 4 pași (Răspuns → Cine ești → Detalii → Mesaj)
- [x] Progress bar subtil (verde, animat)
- [x] Animații slide stânga/dreapta între pași
- [x] Pas 3 sărit automat dacă răspuns = "Nu pot veni"
- [x] Auto-avansare după selecția răspunsului (360ms delay)
- [x] Validare inline cu shake animation
- [x] Confirmare finală: pagină dedicată cu confetti (canvas-confetti CDN)

### 3.2 Dashboard gestionare invitați
**Status:** `[x]` COMPLET (import și reminder individual — eliminat din scope)

**Tabel invitați:**
- [x] Coloane: Nume + grupuri | Status (da/nu/poate) | Persoane | Email | Meniu | Mesaj/Alergii | Data | Prezent | Acțiuni
- [x] Filtre: Status (3-way) / Grup / Invitație / Căutare text
- [x] Sortare: Data desc / Nume A-Z / Persoane desc
- [x] KPI cards: Confirmate / Nu vin / Poate / 7 zile / Prezenți fizic

**Acțiuni:**
- [x] Adăugare manuală (cu toate câmpurile noi)
- ~~Import CSV/Excel~~ — eliminat din scope
- [x] Export CSV (cu toate câmpurile: raspuns, email, meniu, alergii)
- [x] Editare date invitat (modal cu AJAX + group checkboxes)
- ~~Trimitere reminder individual~~ — eliminat din scope (3.4 simplificat)
- [x] Marcare "prezent fizic" — AJAX toggle, fără reload
- [x] Ștergere invitat (cu confirmare JS)

### 3.3 Grupuri & Etichete
**Status:** `[x]` COMPLET

- [x] Creare grupuri custom (nume + culoare hex) per invitație
- [x] Un invitat poate fi în mai multe grupuri (ManyToMany)
- [x] Filtrare dashboard după grup
- [x] Comunicare targetată per grup — via 3.5 WhatsApp Generator
- [x] Statistici confirmare per grup (total / confirmați / nu vin / poate + progress bar colorat)
- [x] Pagină dedicată `/grupuri/` cu grid de carduri
- [x] Pagină detaliu grup `/grupuri/<pk>/` cu tabel membri
- [x] Asignare invitați din edit modal (checkboxes colorate, AJAX)
- [x] Etichete colorate vizibile în tabelul Răspunsuri

### 3.4 Email automat (SendGrid)
**Status:** `[~]` (notificare organizator implementată; flow-uri guest eliminate din scope)

- [x] Notificare organizator la fiecare RSVP primit
- [x] Notificare first-view (prima deschidere a invitației)
- ~~Confirmare RSVP towards guest~~ — eliminat (user decision)
- ~~Reminder pre-eveniment~~ — eliminat
- ~~Notificare galerie live~~ — eliminat
- ~~eCard mulțumire~~ — eliminat

### 3.5 Generator mesaje WhatsApp
**Status:** `[x]` COMPLET

*Fără stocare numere. Organizatorul trimite, platforma generează.*

- [x] Selectare tip mesaj: Invitație / Reminder / Galerie
- [x] Filtrare: grup țintă + status răspuns (toți / confirmați / neconfirmați / poate / nu vin)
- [x] Mesaj personalizat per invitat (prenume, eveniment, dată, locație, linkuri)
- [x] Buton "WhatsApp" per mesaj (wa.me/?text= — contact picker)
- [x] Buton "Copiază" per mesaj + "Copiază toate" bulk
- [x] Preview complet al mesajului în card

**Template-uri generate:**
```
INVITAȚIE:
"Bună [Nume]! Te invităm cu drag la [Eveniment] 🎉
📅 [Data] · 📍 [Locație]
Confirmă prezența: [link RSVP]
Detalii complete: [link mini-site]"

REMINDER (neconfirmați):
"Bună [Nume]! Mai sunt [X] zile până la [Eveniment] 💍
N-am primit încă răspunsul tău 🙏
Confirmă în 2 minute: [link RSVP]"

GALERIE:
"Bună [Nume]! Galeria foto e live 📸🎊
Toate amintirile de la [Eveniment], într-un singur loc.
Accesează: [link galerie]"
```

---

## FAZA 4 — GALERIA FOTO/VIDEO
### Săptămânile 9–12 | Prioritate: 🔴 CRITICĂ

> **Produsul tău de intrare pe piață. Trebuie să fie impecabil vizual și funcțional.**

### 4.1 Arhitectura galeriei

```
VIEW INVITAT (public)              VIEW ORGANIZATOR (overlay)
─────────────────────              ──────────────────────────
Timeline cronologic                Același timeline +
Upload rapid (QR + buton)          Butoane aprobare/respingere per item
Guestbook + urări audio            Badge "X în așteptare"
Download propriile poze            Statistici live
                                   Download ZIP complet
                                   Inbox cereri ștergere
```

### 4.2 Momente / Timeline
**Status:** `[ ]` — neimplementat (deferred)

**Momente predefinite (editabile de organizator):**
```
✨ Pregătiri     → 10:00
💍 Cununie       → 13:00
🥂 Cocktail      → 15:00
🎊 Petrecere     → 18:00
🌅 After Party   → 23:00
```

**Atribuire conținut:**
- Automată — după ora uploadului
- Manuală — invitatul selectează momentul la upload

**UI Timeline:**
- [ ] Scroll vertical
- [ ] Header sticky per moment la scroll
- [ ] Linie verticală conectoare (gradient din culoarea momentului)
- [ ] Badge count "X în așteptare" (vizibil doar organizatorului)
- [ ] Secțiuni colapsabile

### 4.3 Upload conținut
**Status:** `[~]` (server + UX mobil implementat; procesare media avansată — parțial)

**Tipuri:**
- Foto: JPG, PNG, WEBP — max 20MB/fișier
- Video: MP4, MOV — max 500MB/fișier
- Audio: MP3, M4A, WAV — max 50MB/fișier
- Mesaj text: max 500 caractere

**UX Upload (view invitat):**
- [x] Buton "Adaugă amintire" sticky bottom pe mobil (hidden ≥768px)
- [x] Bottom sheet cu 2 tab-uri: 📷 Foto/Video | 💬 Mesaj (audio/melodie deferred)
- [x] Câmp "Numele tău" (memorat localStorage pentru sesiune)
- [x] Drag & drop desktop / tap-to-select mobil
- [x] Progress bar per fișier (XMLHttpRequest upload.progress)
- [x] Confirmare: "Amintirea ta a fost trimisă! ✨ Organizatorul o va aproba în curând."

**Server — endpoint guest upload cu token:** `[x]` COMPLET (`/galerie-publica/<slug>/upload-guest/`)
- [x] Validare token acces din sesiune
- [x] `uploader_name` salvat pe `GalleryMedia`
- [x] Aprobat automat dacă `gallery_auto_approve=True`, altfel pending
- [x] Notificare email owner la upload

**Procesare server:**
- [x] Compresie automată poze Pillow (max 2MP, JPEG 85%, in-place după upload)
- [ ] Thumbnail video ffmpeg
- [ ] Waveform audio ffmpeg pentru player vizual
- [ ] Watermark opțional (numele evenimentului, colț dreapta-jos)
- [ ] Stocare: AWS S3 sau Cloudflare R2

### 4.4 Sistem moderare
**Status:** `[x]` COMPLET (backend + pagina statistici/moderare)

**Fluxul standard:**
1. Invitat uploadează → item apare cu status "în așteptare" (`approved=False`)
2. [x] Organizatorul vede items pending în pagina `/galerie/<uuid>/statistici/`
3. [x] Aprobă ✓ → `POST /galerie-publica/<slug>/modereaza/` `{action:"approve"}`
4. [x] Respinge ✕ → `POST /galerie-publica/<slug>/modereaza/` `{action:"reject"}` → item șters
5. [x] `GET /galerie-publica/<slug>/pending/` — lista completă pending pentru overlay

**[x]** Auto-aprobare: `gallery_auto_approve` pe `Invitatie` — toggle via `POST /galerie-publica/<slug>/auto-aprobare/`
**[x]** `_get_gallery_media_page(include_pending=True)` — organizatorul vede și pending

### 4.5 Cerere ștergere — FLOW COMPLET
**Status:** `[x]` COMPLET (model + API backend + UI modal pe galeria publică)

*Invitatul NU poate șterge direct. Trebuie să facă cerere.*

```
FLOW:
[x] 1. POST /galerie-publica/<slug>/cerere-stergere/ {media_id, nume, motiv_cod, motiv_text}
[x] 2. Modal UI pe galeria publică (buton "⚑ Cere ștergere" în lightbox + modal cu 4 motive)
[x] 3. Cererea apare în dashboard statistici cu count "X cereri pending"
[x] 4. POST /galerie-publica/<slug>/cerere-stergere/<id>/ {action:"approve"|"reject", mesaj}
[x]    ✓ Aprobă → item_galerie.delete()
[x]    ✕ Respinge → status="rejected", item rămâne
[ ] Email confirmare la solicitant (depinde de SendGrid)
```

**Model DB:** `[x]` CREAT — migrare `0031_gallery_phase4`
- `CerereStergere`: item_galerie, solicitat_de_nume, solicitat_de_email, motiv_cod, motiv_text, status, data_cerere, data_decizie, mesaj_organizator
- Motiv choices: poza_urata / inadecvat / gresit / altul

**API endpoints:**
- `[x]` `POST /galerie-publica/<slug>/cerere-stergere/` — creare cerere (guest)
- `[x]` `POST /galerie-publica/<slug>/cerere-stergere/<id>/` — procesare (owner)
- `[x]` `GET /galerie-publica/<slug>/cereri/` — lista cereri cu filtru status

### 4.6 Guestbook — Mesaje text
**Status:** `[x]` COMPLET (backend + UI frontend + export print)

- [x] Model `GuestbookMessage` — autor_nume, autor_email, mesaj (max 500), approved, created_at
- [x] `GET /galerie-publica/<slug>/guestbook/` — returnează aprobate (guest) sau toate (owner)
- [x] `POST /galerie-publica/<slug>/guestbook/` — invitatul adaugă mesaj (pending)
- [x] `POST /galerie-publica/<slug>/guestbook/<id>/` — owner aprobă/șterge
- [x] Count pending_count returnat în GET (vizibil organizatorului)
- [x] Secțiune UI pe galeria publică (tab "💬 Guestbook" cu badge pending)
- [x] Card elegant per mesaj (avatar inițiale colorate + nume + data + mesaj italic Cormorant)
- [x] Export print elegant — `GET /galerie/<uuid>/guestbook/print/` — template CSS @media print

### 4.7 Urări vocale — Audio
**Status:** `[ ]` — neimplementat (deferred)

- [ ] Înregistrare din browser (WebRTC MediaRecorder API)
- [ ] Durată maximă 3 minute
- [ ] Waveform animat în timp real la înregistrare
- [ ] Preview înainte de trimitere
- [ ] Player cu waveform static în galerie
- [ ] Download individual (organizator)

### 4.8 Download & Export
**Status:** `[~]` (ZIP + print guestbook implementate; stocare garantată + reminder — deferred)

- [x] Download poză individuală (link direct din lightbox)
- [x] Download toate pozele proprii ca ZIP (invitat) — `GET /galerie-publica/<slug>/download-zip/?token=...`
- [x] Download TOATE pozele evenimentului ca ZIP (organizator) — `GET /galerie/<uuid>/download-zip/`
- [x] Export guestbook printabil (organizator) — `GET /galerie/<uuid>/guestbook/print/` (CSS @media print)
- [ ] Stocare garantată: Starter 3 luni / Esențial 6 luni / Complet 12 luni / Premium 24 luni
- [ ] Email reminder cu 30 zile înainte de expirare

### 4.9 QR Code
**Status:** `[~]` (generare PNG implementată; versiune decorativă + printabile — `[ ]`)

- [x] QR unic per eveniment — generat la cerere via `GET /galerie/<uuid>/qr/`
- [x] Scanare → deschide galeria publică (link direct)
- [x] Descărcabil PNG — culori din design system (`#172a1e` pe `#fbf9f4`)
- [x] Buton "Descarcă QR" în pagina statistici galerie
- [ ] Versiune decorativă: QR cu logo/inițiale eveniment în centru
- [ ] Template-uri printabile: card de masă A6, poster A4

### 4.10 Statistici galerie live
**Status:** `[x]` COMPLET — pagina `/galerie/<uuid>/statistici/`

```
Dashboard galerie — date live:
[x] ├── Total fișiere (aprobate + pending)
[x] ├── Total poze / videoclipuri (separat)
[x] ├── Total pending (fișiere în așteptare)
[x] ├── Total mesaje guestbook (aprobate / pending)
[x] ├── Cereri ștergere în așteptare
[x] ├── Nr. contribuitori unici (uploader_name distinct)
[x] ├── Storage folosit (MB)
[x] └── Top contributor (cel mai activ invitat)
[ ]     ├── Total descărcări (neimplementat — fără tracking)
[ ]     └── Storage vs. limita planului (necesită integrare Plan)
```

**Template:** `core/templates/utilizator/statistici_galerie.html`
- [x] KPI grid (9 carduri)
- [x] Toggle auto-aprobare inline
- [x] Lista fișiere pending cu butoane Aprobă/Respinge
- [x] Top contributor cu avatar inițiale
- [x] Secțiune QR cu link descărcare
- [x] Link „Statistici & Moderare" pe fiecare album din galeria autentificată

---

## FAZA 5 — ORGANIZARE EVENIMENT
### Săptămânile 12–15 | Prioritate: 🟡 IMPORTANTĂ

### 5.1 Plan mese vizual
**Status:** `[x]`

**Editor drag & drop:**
- [x] Canvas cu sala (forme: dreptunghi / L-shape / rotund)
- [x] Adăugare mese: rotunde (6/8/10 locuri) sau dreptunghiulare
- [x] Naming mese: "Masa 1", "Masa Nașilor" etc.
- [x] Drag invitați din lista laterală → pe masă
- [x] Live search invitați în lista laterală
- [x] Indicatori vizuali: neașezați (roșu) / ășezați (verde)
- [x] Export PDF: plan complet + listă per masă (`/mese/pdf/`)

**Model DB:**
```python
class Masa(models.Model):
    eveniment = models.ForeignKey(Eveniment, on_delete=models.CASCADE)
    nume = models.CharField(max_length=100)
    capacitate = models.IntegerField()
    forma = models.CharField(choices=[('rotunda','Rotundă'),('dreptunghiulara','Dreptunghiulară')])
    pozitie_x = models.FloatField()
    pozitie_y = models.FloatField()

class LocMasa(models.Model):
    masa = models.ForeignKey(Masa, on_delete=models.CASCADE)
    invitat = models.ForeignKey(Invitat, null=True, blank=True)
    numar_loc = models.IntegerField()
```

### 5.2 Buget eveniment
**Status:** `[x]`

**Categorii default:**
Sală & Catering / Muzică & DJ / Foto & Video / Flori & Decorațiuni / Rochie & Costum / Tort / Transport / Invitații / Inele / Luna de miere / Altele

**Funcționalități:**
- [x] Adăugare categorie custom
- [x] Per categorie: buget planificat vs. cheltuit efectiv
- [x] Adăugare cheltuieli individuale cu dată + upload factură foto
- [ ] Modul "Daruri primite" — suma totală primită (manual sau din modul Dar Digital)
- [x] Calculare automată: Total cheltuit / Total primit / Sold
- [x] Grafic donut distribuție cheltuieli per categorie (Chart.js, date reale din DB)
- [x] Export PDF raport complet (`/buget/export/pdf/`) — Excel rămâne deferred

### 5.3 Checklist organizare
**Status:** `[~]` (model + API + UI complet; atribuire colaborator + email deadline — `[ ]`)

**Timeline sugestii automate** (calculate relativ la data evenimentului):
```
12 luni înainte: Alege data, stabilește bugetul, rezervă sala
9 luni înainte:  Fotograf, videograf, DJ/formație
6 luni înainte:  Trimite invitații, rochie/costum, luna de miere
3 luni înainte:  Meniu, tort, florist
1 lună înainte:  Plan mese, transport invitați, confirmări finale
1 săptămână:     Probe, detalii finale cu toți furnizorii
```

**Model DB:** `[x]` — `ChecklistTask(invitation, titlu, deadline, completed, completed_at, order, created_at, assignee_name)`

**API:** `[x]` — `GET /checklist/?inv=<uuid>` · `POST /checklist/api/` · `POST|DELETE /checklist/api/<id>/` · `POST /checklist/suggestii/` · `POST /checklist/reorder/`

**Funcționalități:**
- [x] Bifă task → toggle imediat cu AJAX
- [x] Adăugare task custom (titlu + dată limită)
- [x] Atribuire task unui colaborator (`assignee_name` câmp + UI în formular + afișare)
- [x] Dată limită per task (highlight roșu dacă depășită)
- [ ] Notificare email la apropierea deadline-ului (deferred — necesită cron)
- [x] Progress bar global "X% gata"
- [x] Generare automată 16 taskuri sugerate cu deadline relativ la data evenimentului
- [x] Link în sidebar + intrare în navigare

### 5.4 Timeline / Desfășurător eveniment
**Status:** `[~]` (model + API + UI complet; share read-only + export PDF — `[ ]`)

**Model DB:** `[x]` — `MomentEveniment(invitation, titlu, ora, descriere, responsabil, order)`

**API:** `[x]` — `GET /timeline/?inv=<uuid>` · `POST /timeline/api/` · `POST|DELETE /timeline/api/<id>/`

- [x] Adăugare momente cu oră, descriere, responsabil
- [x] Timeline vizual vertical cu linie temporală (CSS)
- [x] Sortare automată după oră la adăugare
- [x] Link share read-only (pentru nași, echipa de la eveniment) — `/inv/<slug>/timeline/`
- [x] Export PDF pentru echipă — `/timeline/pdf/`
- [ ] Sincronizare cu momentele din galerie (deferred)
- [x] Link în sidebar

### 5.5 Modul Transport & Cazare
**Status:** `[x]`

- [x] Secțiune în mini-site cu info logistice complete (`/inv/<slug>/transport/`)
- [x] Shuttle: toggle activ + detalii text
- [x] Hoteluri recomandate: nume, distanță km, link rezervare, preț estimativ (CRUD)
- [x] Parcare: locație pe hartă (Google Maps URL), gratuită/cu plată, nr. locuri
- [x] Dashboard editor la `/transport/` + public page standalone
- [x] Modele `TransportInfo` (OneToOne) + `HotelRecomandat` (FK), migration 0033

### 5.6 Generator etichete & plicuri
**Status:** `[x]`

- [x] Toți invitații confirmați generați automat ca etichete
- [x] Template etichetă: Nume / Masă (din SeatingPlan) / Cod meniu cu badge color
- [x] Format A4 cu 24 etichete (3 col × 8 rânduri, ~70×37mm), reportlab
- [x] Export PDF la `/etichete/pdf/` + previzualizare grid la `/etichete/`

---

## FAZA 6 — COLABORATORI & ROLURI
### Săptămânile 15–16 | Prioritate: 🟡 IMPORTANTĂ

### 6.1 Roluri predefinite
**Status:** `[x]` COMPLET

```
PROPRIETAR       (owner)         — acces complet + ștergere eveniment + plăți
CO-ORGANIZATOR   (admin)         — acces complet FĂRĂ ștergere eveniment și plăți  [x]
ORGANIZATOR      (organizer)     — editare + invitați + buget + galerie              [x]
NAȘ/NAȘĂ         (nas)           — invitați + plan mese + galerie; NU buget          [x]
EVENT PLANNER    (event_planner) — totul editabil; NU schimbare pachete/plăți        [x]
FOTOGRAF         (fotograf)      — upload galerie + download; nimic altceva          [x]
VIZUALIZATOR     (viewer)        — read-only complet                                 [x]
PERSONALIZAT     (custom)        — permisiunile setate manual prin perm_* toggle-uri [x]
```

### 6.2 Permisiuni granulare
**Status:** `[x]`

Toggle individual per colaborator (7 câmpuri nullable pe `EventCollaborator`, migration 0034):
- [x] Vede / editează lista invitați (`perm_invitati`)
- [x] Vede / editează bugetul (`perm_buget`)
- [x] Vede / moderează galeria (`perm_galerie`)
- [x] Vede / editează planul mese (`perm_plan_mese`)
- [x] Vede statistici (`perm_statistici`)
- [x] Vede / editează checklist (`perm_checklist`)
- [x] Vede / editează mini-site-ul (`perm_minisite`)
- [x] UI în `/colaboratori/` — buton "Permisiuni" per colaborator cu save AJAX

### 6.3 Invitare colaborator
**Status:** `[x]`

- [x] Email invitație cu link unic (expiră 7 zile)
- [x] Colaboratorul creează cont sau se loghează cu cont existent
- [x] Notificare organizator la acceptare
- [x] Revocare acces oricând

### 6.4 Log activitate
**Status:** `[x]` COMPLET

**Model DB:** `[x]` — `ActivityLog(invitation, user, user_name, action, detail, created_at)`

**Acțiuni logate automat:**
- `[x]` Invitat șters (RSVP deleted)
- `[x]` Invitat marcat prezent
- `[x]` Poze aprobate/respinse în galerie
- `[x]` Task checklist finalizat
- `[x]` Colaborator adăugat/eliminat

**Pagina `/colaboratori/activitate/`:**
- `[x]` Filtrare după tip acțiune / colaborator / perioadă (7/14/30 zile)
- `[x]` Export log PDF (`?format=pdf`)
- `[x]` Link "📋 Log activitate" în pagina Colaboratori

**Helper:** `core/views/_log.py` — `log_activity(invitation, user, action, detail="")` non-blocking

---

## FAZA 7 — FEATURES SOCIALE & VIRALE
### Săptămânile 17–18 | Prioritate: 🟡 IMPORTANTĂ

### 7.1 Playlist colaborativ pentru DJ
**Status:** `[x]`

**Model DB:** `[x]` — `MelodieSugerate(invitation, titlu, artist, mesaj_dj, sugerat_de, votes)` + `VotMelodie(melodie, session_key)` (unique_together)

**API public:** `[x]` — `GET /inv/<slug>/playlist/` · `POST /inv/<slug>/playlist/sugestie/` · `POST /inv/<slug>/playlist/<id>/vot/`
**Dashboard:** `[x]` — `GET /playlist/?inv=<uuid>` · `DELETE /playlist/<id>/sterge/`

- [x] Sugerează melodie din mini-site (Titlu + Artist + Mesaj DJ + Nume invitat)
- [x] Votare / retragere vot ❤️ (sesiune browser, unique per sesiune)
- [x] Dashboard organizator: lista sortată după voturi cu counter
- [x] Ștergere melodie din dashboard
- [x] Export PDF / CSV pentru DJ — `GET /playlist/export/csv/` + `GET /playlist/export/pdf/`
- [ ] Opțional: Spotify search API
- [x] Link în sidebar

### 7.2 Sondaje & Votare
**Status:** `[x]`

**Tipuri:** Alegere simplă / Rating 1–5 / Alegere multiplă / Text liber

**Model DB:** `[x]` — `Sondaj(invitation, intrebare, tip, activ, expira_la)` + `OptiuneSondaj(sondaj, text, order)` + `RaspunsSondaj(sondaj, optiune, raspuns_text, rating, session_key)`

**API public:** `[x]` — `GET /inv/<slug>/sondaje/` · `POST /inv/<slug>/sondaje/<id>/raspunde/`
**Dashboard:** `[x]` — `GET /sondaje/?inv=<uuid>` · `POST /sondaje/api/` · `POST|DELETE /sondaje/api/<id>/`

- [x] Creare sondaj în dashboard (toate tipurile suportate)
- [x] API public pentru mini-site (answered state per sesiune)
- [x] Rezultate live în dashboard (progress bars per opțiune)
- [x] Toggle activ/inactiv per sondaj
- [x] Dată expirare sondaj (verificată la răspuns)
- [x] Export rezultate (CSV/PDF) — `GET /sondaje/export/csv/` + `GET /sondaje/export/pdf/`
- [x] Link în sidebar

### 7.3 eCard mulțumire post-eveniment
**Status:** `[x]`

**URL editor (organizator):** `GET /ecard/?inv=<uuid>` — selectează poză din galerie, scrie mesaj + semnătură
**URL public (invitați):** `GET /inv/<slug>/ecard/` — card elegant, printabil + share

- [x] Organizatorul selectează poză din galerie ca fundal
- [x] Text personalizat de mulțumire (max 500 caractere)
- [x] Semnătură personalizabilă
- [x] Design elegant: Noto Serif italic, fundal ivory, ornament ✦
- [x] Pagina publică: print PDF + buton partajare nativă (Web Share API)
- [x] Trimitere email broadcast la toți invitații cu email confirmat — `POST /ecard/broadcast/`
- [x] Link în sidebar

### 7.4 Dar digital
**Status:** `[x]`

**Integrare Stripe Payment Intent:**

- [x] Organizatorul activează modulul + setează mesaj intro + sume sugerate
- [x] Pagină "Dă un dar" în mini-site (`GET /inv/<slug>/dar/`) — activabilă/dezactivabilă
- [x] Sume sugerate configurabile (default 50/100/200/500 RON) + Custom
- [x] Mesaj personal de la donator
- [x] Stripe Payment Intent + confirmare frontend (Stripe.js v3)
- [x] Webhook `payment_intent.succeeded` → marchează dar ca plătit
- [x] Dashboard: total primit, per donator, status, istoric (`GET /dar-digital/`)
- [x] Email receipt automat per donație (`emails/dar_receipt.html`)
- [x] Sincronizare cu modul buget (categorie "Daruri digitale" auto-creată)

### 7.5 Wishlist / Listă cadouri
**Status:** `[x]`

**Model DB:** `[x]` — `ProdusWishlist(invitation, titlu, link, pret_estimativ, imagine_url, rezervat, rezervat_de, order)`

**API public:** `[x]` — `GET /inv/<slug>/wishlist/` · `POST /inv/<slug>/wishlist/<id>/rezerva/`
**Dashboard:** `[x]` — `GET /wishlist/?inv=<uuid>` · `POST /wishlist/api/` · `POST|DELETE /wishlist/api/<id>/`

- [x] Organizatorul adaugă produse cu titlu, link, preț estimativ, imagine URL
- [x] Auto-fetch og:image + titlu din link — `POST /wishlist/fetch-url/` (HTMLParser + requests)
- [x] Grilă vizuală cu imagine produs + badge "Rezervat"
- [x] Invitatul poate rezerva → produs marcat rezervat
- [x] Invitații NU văd cine a rezervat (rezervat_de hidden în API public)
- [x] Organizatorul vede cine a rezervat ce în dashboard
- [x] Contoare KPI: Total / Rezervate / Disponibile
- [x] Link în sidebar

---

## FAZA 8 — STATISTICI COMPLETE
### Săptămânile 18–19 | Prioritate: 🟡 IMPORTANTĂ

### 8.1 Dashboard statistici pre-eveniment
**Status:** `[x]`

```
INVITAȚI
├── Cards: Total / Confirmați (%) / Refuzuri / Neconfirmați
├── Line chart: Evoluție confirmări în timp
├── Donut chart: Distribuție meniu
└── Tabel: Confirmări per grup

INVITAȚIE
├── Total deschideri + unice (estimat)
├── Line chart: Deschideri pe ore/zile
└── Distribuție device: mobil vs. desktop

BUGET
├── Planificat / Cheltuit / Remaining
├── Donut: Distribuție cheltuieli per categorie
└── Progress bars per categorie

CHECKLIST
└── X/Y taskuri completate + progress bar

GALERIE
└── Storage utilizat / disponibil (progress bar)
```

### 8.2 Raport post-eveniment (generat automat)
**Status:** `[x]`

Generat automat la 24h după data evenimentului:

```
RAPORT EVENIMENT — [Nume eveniment] · [Data]
════════════════════════════════════════════

📊 INVITAȚI
   Confirmați: X | Prezenți efectiv: Y | Rata prezență: XX%

📸 GALERIE
   Poze: X | Video-uri: X | Mesaje: X | Urări audio: X
   Uploaderi unici: X | Descărcări totale: X

💰 BUGET FINAL
   Planificat: X lei | Cheltuit: X lei
   Daruri primite: X lei | Sold: +/- X lei

🎵 TOP 5 MELODII SUGERATE

📥 EXPORTURI: PDF Raport / PDF Guestbook / ZIP Poze / Excel Buget
```

---

## FAZA 9 — SUPORT & HELP CENTER
### Săptămânile 19–20 | Prioritate: 🟢 STANDARD

### 9.1 Structura Help Center
**Status:** `[x]`

```
/suport/
├── Primii pași
│   ├── Cum creez primul eveniment
│   ├── Cum personalizez invitația
│   ├── Cum trimit invitațiile
│   └── Cum adaug colaboratori
├── Invitați & RSVP
│   ├── Cum personalizez formularul RSVP
│   ├── Cum trimit remindere
│   ├── Cum import dintr-un Excel
│   └── Cum export lista de invitați
├── Galerie foto
│   ├── Cum activez galeria
│   ├── Cum funcționează QR-ul la eveniment
│   ├── Cum moderez conținutul
│   └── Cum descarc toate pozele
├── Mini-site
│   ├── Cum personalizez mini-site-ul
│   ├── Ce este subdomeniu custom
│   └── Cum activez traducerile
├── Plăți & Pachete
│   ├── Ce include fiecare pachet
│   ├── Cum fac upgrade
│   └── Politica de rambursare
└── Probleme frecvente (FAQ)
```

**UX Help Center:**
- [x] Căutare live full-text în articole
- [ ] Articole cu screenshots + GIF-uri demonstrative (conținut editorial, nu cod)
- [x] Rating articol: "Ți-a fost util?" (👍 / 👎) — `POST /suport/<slug>/rating/`, session-based, migration 0038
- [x] "Nu ai găsit răspunsul?" → link contact direct pe fiecare pagină articol

### 9.2 Ajutor contextual în aplicație
**Status:** `[x]`

*Principiul "info la fiecare element":*

- [x] Buton `?` global fix (bottom-right) pe toate paginile dashboard — deschide panel ajutor
- [x] Hover pe elemente cu `data-help="..."` → tooltip flotant
- [x] Fiecare pagină cheie are `{% block page_help_text %}` cu overview + link articol suport (checklist, mese, galerie, buget, colaboratori)

**Exemple:**
```
Plan Mese → "?" → "Trage invitații din lista din dreapta direct
                    pe masa dorită. Poți redenumi orice masă."
                    [Aflați mai mult →]

Galerie → "?" → "Pozele uploadate necesită aprobarea ta înainte
                  să fie vizibile în galerie publică."
                  [Aflați mai mult →]
```

---

## FAZA 10 — SITE MARKETING
### Săptămânile 20–22 | Prioritate: 🔴 CRITICĂ

### 10.1 Landing page principal (fioriuniti.ro)
**Status:** `[~]` (hero, social proof, 6 feature cards, galerie highlight, pachete, FAQ×8, CTA final — complet; testimoniale reale, blog, `/despre` — deferred)

```
HERO (asimetric, editorial)
├── Headline Noto Serif display-lg — offset la stânga
├── Sub-headline DM Sans — propunere de valoare clară
├── CTA primar: "Creează evenimentul gratuit"
├── CTA secundar: "Vezi demo live"
└── Visual: screenshot animat / video demo 30s

SOCIAL PROOF
├── Nr. evenimente create
├── Nr. amintiri stocate în galerie
└── 3 testimoniale reale cu foto

FUNCȚIONALITĂȚI (6 feature cards)
├── Invitație elegantă → link instant
├── RSVP & gestionare automată
├── Galerie foto/video cronologică
├── Mini-site complet al evenimentului
├── Buget & organizare all-in-one
└── Colaboratori cu roluri granulare

SECȚIUNEA GALERIE (produsul de intrare)
├── Demo visual animat al galeriei
├── "Prima platformă din România cu galerie foto cronologică"
└── CTA: "Încearcă galeria pentru evenimentul tău"

PACHETE & PREȚURI
├── Tabel comparativ 4 pachete
└── CTA per pachet

FAQ (8 întrebări)

FOOTER
├── Logo + tagline
├── Linkuri navigare
├── Social: Instagram / TikTok / Facebook
└── Legal: Termeni / Confidențialitate / GDPR
```

**Pagini separate:**
- [x] `/galerie-foto` — Landing page dedicat produsului galerie
- [x] `/preturi` — Pachete detaliate cu comparativ complet
- [ ] `/modele` — Catalog template-uri (pagină SEO puternică)
- [x] `/blog` — Blog SEO cu model Django (`ArticolBlog`) + admin + sitemap
- [x] `/despre` — Brand story + misiune

### 10.2 SEO Strategy — Primele 3 luni
**Status:** `[~]` (tech SEO complet; articole blog de scris în admin)

**Articole prioritare:**
1. "Galerie foto nuntă online — cum strângi toate pozele invitaților"
2. "Invitație digitală vs. tipărită — care e mai bună în 2026"
3. "Cum gestionezi confirmările la nuntă fără stres"
4. "Cele mai frumoase template-uri invitații botez 2026"
5. "Planul mesei la nuntă — ghid complet cu template descărcabil"

**Tech SEO:**
- [x] Meta title + description per pagină
- [x] OG tags pentru toate paginile
- [x] Schema.org markup (WebApplication pe index, FAQPage pe preturi, BlogPosting pe articole blog)
- [x] Sitemap XML (`/sitemap.xml`) + robots.txt (`/robots.txt`)
- [x] Font preload hints (LCP) în ambele base templates

---

## FAZA 11 — PLĂȚI & STRIPE
### Săptămânile 22–24 | Prioritate: 🔴 CRITICĂ

### 11.1 Integrare Stripe
**Status:** `[x]` (redirect Stripe implementat și funcțional)

- [x] Checkout flow: selectare pachet → redirect Stripe Checkout → confirmare
- [x] Invoice PDF automat per plată (template propriu + Stripe invoice)
- [x] Webhook handlers: `checkout.session.completed` implementat
- [x] Dashboard plăți în `/cont/plati/` (istoric, descărcare facturi)
- [x] Email confirmare plată (`send_payment_receipt`)
- [!] Stripe Elements embedded (modal fără redirect) — neimplementat, folosim redirect
- [~] Apple Pay / Google Pay — card suportat; wallet payments neconfigurate

### 11.2 Upsell flow
**Status:** `[ ]`

- [ ] Banner non-intruziv la 80% utilizare stocare galerie
- [ ] Email automat la 24h după eveniment (oferta add-on galerie)
- [ ] Pagina upgrade cu comparativ vizual: pachet actual → superior

---

## 📱 INVENTAR COMPLET PAGINI

### app.fioriuniti.ro
```
/login                       Autentificare ✅
/register                    Înregistrare ✅
/dashboard                   Hub principal ✅
/eveniment/nou               Creator eveniment nou ✅
/invitatie/editare/          Editor invitație ✅
/checklist/                  Checklist organizare ✅
/timeline/                   Desfășurător eveniment ✅
/transport/                  Transport & Cazare ✅
/etichete/                   Generator etichete (preview) ✅
/etichete/pdf/               Generator etichete (PDF download) ✅
/mese/                       Plan mese vizual ✅
/buget/                      Tracker buget ✅
/galerie/                    Management galerie foto ✅
/galerie/<uuid>/statistici/  Statistici & moderare galerie ✅
/galerie/<uuid>/qr/          QR Code galerie ✅
/galerie/<uuid>/download-zip/ Download ZIP complet (organizator) ✅
/galerie/<uuid>/guestbook/print/ Export guestbook printabil ✅
/playlist/                   Playlist DJ colaborativ ✅
/sondaje/                    Sondaje & votare ✅
/wishlist/                   Wishlist / Listă cadouri ✅
/ecard/                      eCard mulțumire (editor) ✅
/stats/                      Dashboard statistici complete ✅
/raport/                     Raport post-eveniment ✅
/colaboratori/               Management colaboratori + permisiuni granulare ✅
/grupuri/                    Grupuri invitați ✅
/grupuri/<pk>/               Detaliu grup ✅
/whatsapp/                   Generator mesaje WhatsApp ✅
/cont/setari/                Setări cont ✅
/cont/plati/                 Istoric plăți & facturi ✅
/preturi/                    Upgrade pachet ✅
/suport/                     Help Center ✅
/suport/<slug>/              Articol suport ✅
/invitatie/<id>/statistici/  Statistici per invitație ✅
```

### inv/[slug]/ (public — galerie + features sociale)
```
/inv/<slug>/galerie/         Galerie publică + upload invitați ✅
/inv/<slug>/playlist/        API playlist DJ ✅
/inv/<slug>/sondaje/         API sondaje ✅
/inv/<slug>/wishlist/        API wishlist (rezervare) ✅
/inv/<slug>/ecard/           eCard mulțumire public ✅
/inv/<slug>/transport/       Transport & Cazare public ✅
/inv/<slug>/guestbook/       API guestbook ✅
```

### [slug].fioriuniti.ro (mini-site public — neimplementat)
```
/                            Hero + countdown
/confirmare                  RSVP form
/galerie                     Galerie + upload
/guestbook                   Mesaje + urări audio
/detalii                     Logistică (locație, program, transport)
/playlist                    Sugestii melodii DJ
/cadouri                     Wishlist & dar digital
```

### fioriuniti.ro (marketing)
```
/                            Landing page principal
/galerie                     Landing produs galerie
/preturi                     Pachete & pricing
/modele                      Catalog template-uri
/modele/[categorie]          Filtrare categorie
/blog                        Blog SEO
/blog/[slug]                 Articol individual
/suport                      Help Center
/suport/[categorie]          Categorie suport
/suport/[articol]            Articol suport
/despre                      Brand story
/termeni                     Termeni și condiții
/confidentialitate           Politică confidențialitate
/gdpr                        Info GDPR & cookies
```

---

## 📊 TRACKING STATUS FAZE

| Fază | Descriere | Status | Săptămâni | Prioritate |
|------|-----------|--------|-----------|------------|
| 0 | Design System + UI Shell | `[~]` | 1–2 | 🔴 CRITICĂ |
| 1 | Invitații | `[~]` | 3–5 | 🔴 CRITICĂ |
| 2 | Mini-site eveniment | `[x]` | 5–7 | 🔴 CRITICĂ |
| 3 | RSVP & Invitați | `[x]` | 7–9 | 🔴 CRITICĂ |
| 4 | Galerie foto/video | `[~]` | 9–12 | 🔴 CRITICĂ |
| 5 | Organizare eveniment | `[~]` | 12–15 | 🟡 IMPORTANTĂ |
| 6 | Colaboratori & roluri | `[x]` | 15–16 | 🟡 IMPORTANTĂ |
| 7 | Features sociale & virale | `[x]` | 17–18 | 🟡 IMPORTANTĂ |
| 8 | Statistici complete | `[x]` | 18–19 | 🟡 IMPORTANTĂ |
| 9 | Suport & Help Center | `[x]` | 19–20 | 🟢 STANDARD |
| 10 | Site marketing | `[~]` | 20–22 | 🔴 CRITICĂ |
| 11 | Plăți Stripe | `[~]` | 22–24 | 🔴 CRITICĂ |

---

## ❌ EXCLUSE DIN SCOPE

| Funcționalitate | Motiv |
|----------------|-------|
| Numere de telefon invitați | GDPR, responsabilitate, date sensibile |
| WhatsApp direct din platformă | Necesită numere — înlocuit cu generator mesaje |
| Live streaming | Infrastructură costisitoare, există Zoom/YouTube |
| Chat intern colaboratori | Există WhatsApp, overkill pentru MVP |
| Quiz cuplu | Versiunea 2.0 |
| Photobooth virtual cu filtre | Versiunea 2.0 |
| Marketplace furnizori | Produs separat după tracțiune |
| Widget embed extern | Nișă mică, complex tehnic |

---

## 📝 CHANGELOG

### Martie 2026
- `[2026-03-22]` Creat MASTER_PLAN v1.0
- `[2026-03-22]` Definit Design System "The Digital Atelier"
- `[2026-03-22]` Stabilit lista completă: 48 funcționalități incluse, 8 excluse
- `[2026-03-22]` Stabilit strategia lansare cu galeria ca produs principal
- `[2026-03-22]` Definit pachete: Starter(0) / Esențial(79) / Complet(149) / Premium(249)
- `[2026-03-22]` Definit flow cerere ștergere poze (invitat → organizator)
- `[2026-03-22]` Definit mecanism WhatsApp fără stocare numere (generator mesaje)
- `[2026-03-22]` Definit ecosistem complet: 3 domenii + 40+ pagini
- `[2026-03-28]` Finalizat Faza 4 complet: galerie publică, guestbook, moderare, QR, ZIP, print
- `[2026-03-28]` Implementat 5.3 Checklist: model + API + UI + 16 taskuri sugerate automat
- `[2026-03-28]` Implementat 5.4 Timeline/Desfășurător: model + API + UI vizual vertical
- `[2026-03-28]` Implementat 7.1 Playlist DJ: model + API public (vot sesiune) + dashboard
- `[2026-03-28]` Implementat 7.2 Sondaje: 4 tipuri + API public + dashboard cu rezultate live
- `[2026-03-28]` Implementat 7.3 eCard mulțumire: editor + pagina publică print/share
- `[2026-03-28]` Implementat 7.5 Wishlist: model + API + dashboard + rezervare publică
- `[2026-03-28]` Adăugat 6 intrări noi în sidebar pentru toate features noi
- `[2026-03-28]` Migrare 0032: ChecklistTask, MomentEveniment, MelodieSugerate, VotMelodie, Sondaj, OptiuneSondaj, RaspunsSondaj, ProdusWishlist
- `[2026-03-28]` Implementat 5.5 Transport & Cazare: TransportInfo + HotelRecomandat, editor + public page, migration 0033
- `[2026-03-28]` Implementat 5.6 Generator etichete: reportlab PDF A4 24/pag, preview grid, integrare SeatingPlan
- `[2026-03-28]` Implementat 6.2 Permisiuni granulare: 7 câmpuri perm_* pe EventCollaborator, UI AJAX, migration 0034
- `[2026-03-28]` Implementat 8.1 Statistici complete: Chart.js donut RSVP, meniu, line charts, bar grupuri, budget bars la /stats/
- `[2026-03-28]` Implementat 8.2 Raport post-eveniment: pagina /raport/ printabilă cu toate datele agregate
- `[2026-03-28]` Actualizat 10.1 Landing page: hero editorial, social proof real din DB, 6 feature cards, galerie highlight, prețuri, FAQ×8
- `[2026-03-28]` Adăugat Statistici + Raport în sidebar; actualizat inventar pagini complet
- `[2026-03-28]` Finalizat Faza 5 complet: 5.1 Export PDF mese, 5.2 donut chart + Export PDF buget, 5.3 assignee_name checklist (migration 0035), 5.4 timeline share read-only + Export PDF
- `[2026-03-28]` Finalizat Faza 6 complet: 6.1 roluri nas/event_planner/fotograf/custom (ROLE_DESCRIPTIONS), 6.4 ActivityLog (migration 0036) + log_activity helper + logging în RSVP/galerie/checklist/colaboratori + pagina /colaboratori/activitate/ cu filtre + export PDF
- `[2026-03-29]` Finalizat Faza 8 complet: 8.2 email raport post-eveniment — management command `send_raport_emails` + template email + helper `send_raport_post_eveniment()`; rulare via cron `0 10 * * * python manage.py send_raport_emails`
- `[2026-03-29]` Finalizat Faza 9 complet: 9.1 rating articol (migration 0038, endpoint POST /suport/<slug>/rating/, session-based), secțiune "Nu ai găsit răspunsul?" pe articol; 9.2 buton ? global în base_dashboard, sistem tooltips data-help JS, bloc page_help_text pe 5 pagini cheie
- `[2026-03-29]` Finalizat Faza 7 complet: 7.1 export PDF+CSV playlist, 7.2 export CSV+PDF sondaje, 7.3 eCard broadcast email la invitați confirmați, 7.4 Dar digital Stripe Payment Intent (models DarDigital+DaruriPrimite, migration 0037, dashboard, public page, webhook, budget sync, email receipt), 7.5 wishlist auto-fetch og:image+titlu din URL

---

*fioriuniti.ro · Green Pheonix Concept SRL · Brașov, România*
*Actualizează `[ ]` → `[x]` după fiecare funcționalitate implementată.*
