"""
Data migration: seed the 5 priority SEO blog articles for Fiori Uniti.
"""
from django.db import migrations
from django.utils.text import slugify


ARTICLES = [
    {
        "titlu": "Galerie foto nuntă online — cum strângi toate pozele invitaților",
        "slug": "galerie-foto-nunta-online",
        "categorie": "nunta",
        "excerpt": (
            "Invitații tăi au sute de poze de la nunta ta, răspândite pe telefoane și în cloud-uri diferite. "
            "Descoperă cum o galerie foto colectivă îți aduce toate amintirile într-un singur loc, fără să trimiți "
            "zeci de mesaje pe WhatsApp."
        ),
        "continut_html": """<h2>De ce ai nevoie de o galerie foto colectivă?</h2>
<p>La o nuntă obișnuită, fiecare invitat face între 20 și 80 de fotografii. Dacă ai 80 de invitați, asta înseamnă potențial <strong>peste 3.000 de poze</strong> — pe telefoane diferite, în calitate diferită, la unghiuri pe care fotograful profesionist nu le-a surprins.</p>
<p>Problema clasică: cum le aduni? Grupul de WhatsApp devine rapid imposibil de gestionat, Google Drive necesită cont Google, iar AirDrop funcționează doar pe Apple. Există o soluție mai elegantă.</p>

<h2>Galeria colectivă din invitația digitală</h2>
<p>Fiori Uniti include o galerie foto colectivă direct în invitația digitală. Invitații deschid link-ul pe care l-ai trimis deja, apasă „Adaugă poze" și uploadează direct din telefon — fără aplicație, fără cont.</p>
<p>Avantajele față de alternativele clasice:</p>
<ul>
  <li><strong>Un singur link</strong> — același pe care l-ai trimis pentru RSVP</li>
  <li><strong>Acces fără cont</strong> — oricine poate adăuga, nu doar cei cu cont Google</li>
  <li><strong>Moderare</strong> — tu aprobați ce apare public în galerie</li>
  <li><strong>Download în bulk</strong> — descarci tot archiva ZIP cu un click</li>
</ul>

<h2>Cum motivezi invitații să uploadeze</h2>
<p>Cel mai eficient moment este chiar la eveniment, nu după. Câteva tactici care funcționează:</p>
<ol>
  <li><strong>Anunțul verbal</strong> — spune-le înainte de a pleca: „Link-ul din invitație e activ, vă rugăm să adăugați pozele"</li>
  <li><strong>QR code pe mese</strong> — printează un QR mic pe cartonașele de la mese care deschide direct galeria</li>
  <li><strong>Reminder după 3 zile</strong> — un mesaj scurt pe WhatsApp cu link-ul galeriei</li>
</ol>

<h2>Ce faci cu pozele după ce le-ai strâns?</h2>
<p>Odată descărcate, ai câteva opțiuni populare:</p>
<ul>
  <li>Creezi un album foto fizic din cele mai bune 50–100 poze (servicii ca Albelli sau CEWE)</li>
  <li>Faci un slideshow video cu muzică pentru aniversare</li>
  <li>Partajezi un link privat cu familia din afara țării</li>
</ul>
<p>Galeria rămâne activă cât timp invitația ta este activă pe Fiori Uniti — suficient timp să strângi tot ce au surprins invitații tăi.</p>""",
        "publicat": True,
        "featured": True,
    },
    {
        "titlu": "Invitație digitală vs. tipărită — care e mai bună în 2026",
        "slug": "invitatie-digitala-vs-tiparita-2026",
        "categorie": "invitatii",
        "excerpt": (
            "Invitațiile tipărite sunt tradiționale și elegante, dar cele digitale oferă RSVP în timp real, "
            "galerie foto și zero costuri de imprimare. Comparăm sincer ambele variante ca să poți decide ce e "
            "potrivit pentru evenimentul tău."
        ),
        "continut_html": """<h2>Situația în 2026</h2>
<p>Cu câțiva ani în urmă, invitația digitală era percepută ca o opțiune de buget sau de leneși. Astăzi lucrurile s-au schimbat fundamental: designerii de top creează template-uri digitale la fel de sofisticate ca cele tipărite, iar funcționalitățile adăugate (RSVP, galerie, meniu, program) fac ca versiunea fizică să pară, prin comparație, statică.</p>

<h2>Costurile reale</h2>
<p>Să facem o comparație directă pentru o nuntă cu 100 de invitați:</p>
<ul>
  <li><strong>Tipărite (standard):</strong> 200–400 lei design + 300–600 lei imprimare + 200–400 lei plicuri + timbre = <strong>700–1.400 lei</strong></li>
  <li><strong>Tipărite (premium, letterpress):</strong> 2.000–5.000+ lei</li>
  <li><strong>Digitale Fiori Uniti:</strong> <strong>sub 200 lei</strong> pentru pachetul complet cu toate funcționalitățile</li>
</ul>
<p>Diferența merge direct în florărie, catering sau luna de miere.</p>

<h2>Ce oferă fiecare variantă</h2>
<blockquote>Invitația tipărită oferă un obiect fizic pe care unii îl păstrează. Invitația digitală oferă o experiență interactivă care continuă după eveniment.</blockquote>

<p><strong>Invitația tipărită câștigă la:</strong></p>
<ul>
  <li>Emoția de a o ține în mână și de a o deschide</li>
  <li>Potrivire pentru invitați mai în vârstă, mai puțin digitalizați</li>
  <li>Nu depinde de o conexiune la internet</li>
</ul>

<p><strong>Invitația digitală câștigă la:</strong></p>
<ul>
  <li>RSVP în timp real — știi în orice moment câți vin</li>
  <li>Actualizări instant (locație schimbată, ora modificată)</li>
  <li>Galerie foto colectivă după eveniment</li>
  <li>Meniu interactiv, program, hartă</li>
  <li>Trimitere instantanee, fără timbre</li>
  <li>Impact ecologic zero</li>
</ul>

<h2>Soluția hibridă — ce aleg tot mai mulți</h2>
<p>Mulți cupluri în 2026 combină ambele: o invitație tipărită simplă (sau chiar o carte poștală) cu un QR code care deschide invitația digitală completă. Astfel primești emoția fizică și funcționalitatea digitală.</p>
<p>Cartea poștală tipărită costă de 5–10 ori mai puțin decât invitația tradițională și funcționează perfect ca suport pentru QR.</p>

<h2>Concluzia</h2>
<p>Dacă bugetul și practicitatea contează (și contează la toată lumea), invitația digitală este alegerea mai înțeleaptă în 2026. Dacă ai o nuntă foarte formală sau invitați care nu folosesc smartphone-uri, soluția hibridă oferă cel mai bun din ambele lumi.</p>""",
        "publicat": True,
        "featured": False,
    },
    {
        "titlu": "Cum gestionezi confirmările la nuntă fără stres",
        "slug": "cum-gestionezi-confirmari-nunta-fara-stres",
        "categorie": "organizare",
        "excerpt": (
            "Urmărirea confirmărilor este una dintre cele mai stresante părți din organizarea nunții. "
            "Telefoane uitate, mesaje pierdute, răspunsuri neclare. Iată cum automatizezi totul și ai "
            "situația clară în orice moment."
        ),
        "continut_html": """<h2>Problema clasică a RSVP-ului</h2>
<p>Organizezi o nuntă pentru 120 de persoane. Trimiți invitațiile și aștepți confirmările. Două săptămâni mai târziu ai:</p>
<ul>
  <li>40 de confirmări clare</li>
  <li>20 de „poate venim" prin WhatsApp</li>
  <li>15 sunați de mamă sau soacră care au confirmat verbal</li>
  <li>45 fără niciun răspuns</li>
</ul>
<p>Suni 45 de oameni? Trimiți reminder-e? Pe ce platformă? Acesta este scenariul tipic fără un sistem de RSVP digital.</p>

<h2>RSVP digital: cum funcționează</h2>
<p>Cu o invitație digitală Fiori Uniti, fiecare invitat primește un link unic. Când deschide invitația, vede un formular simplu:</p>
<ol>
  <li>Vin / Nu pot veni</li>
  <li>Număr de persoane (dacă aduci partener sau copii)</li>
  <li>Preferință meniu (dacă ai opțiuni)</li>
  <li>Câmp opțional pentru mesaj sau restricții alimentare</li>
</ol>
<p>Tu primești o notificare instant și răspunsul apare în dashboard-ul tău în timp real.</p>

<h2>Dashboard-ul de RSVP — ce poți vedea</h2>
<p>Din contul tău Fiori Uniti poți urmări în orice moment:</p>
<ul>
  <li><strong>Confirmat vin:</strong> X persoane</li>
  <li><strong>Nu pot veni:</strong> Y persoane</li>
  <li><strong>Fără răspuns:</strong> Z invitați</li>
  <li>Export CSV pentru a-l trimite cateringului sau restaurantului</li>
</ul>

<h2>Reminder-ele automate — cel mai valoros feature</h2>
<p>Cu 2 săptămâni înainte de deadline-ul RSVP, invitații care nu au răspuns primesc automat un reminder. Mesajul e personalizat cu numele evenimentului și link-ul direct — nu pare un email generic de masă.</p>
<p>Rezultatul practic: rata de răspuns crește de la ~60% (fără reminder) la ~90%.</p>

<h2>Sfaturi practice</h2>
<ul>
  <li><strong>Setează un deadline clar</strong> — „Vă rugăm să confirmați până pe 15 mai". Fără deadline, oamenii amână.</li>
  <li><strong>Trimite invitațiile cu 6–8 săptămâni înainte</strong> — suficient timp să planifice, destul de aproape să nu uite.</li>
  <li><strong>Pentru invitații mai în vârstă</strong> — sună-i personal după ce trimiți linkul. Confirmarea digitală e backup, nu înlocuitor.</li>
  <li><strong>Exportă lista finală cu 2 zile înainte</strong> — după ce ai închis RSVP-ul, exportul îți dă exact ce are nevoie restaurantul.</li>
</ul>""",
        "publicat": True,
        "featured": False,
    },
    {
        "titlu": "Cele mai frumoase template-uri invitații botez 2026",
        "slug": "template-uri-invitatii-botez-2026",
        "categorie": "botez",
        "excerpt": (
            "De la minimalist pastelat la floral elegant și tipografie serif cu aur — am selectat cele mai "
            "apreciate stiluri de invitații digitale pentru botez în 2026, cu sfaturi despre cum alegi "
            "designul potrivit pentru tema ta."
        ),
        "continut_html": """<h2>Tendințele de design pentru botez în 2026</h2>
<p>Dacă în urmă cu câțiva ani invitațiile de botez erau dominate de roz pudrat sau bleu cu ursuleți, 2026 aduce o paletă mult mai matură și mai personalizată. Părinții de astăzi vor ceva care să reflecte stilul lor, nu un design generic de papetărie.</p>

<h2>Stilurile cele mai căutate</h2>

<h3>1. Minimalist pastelat</h3>
<p>Fundal crem sau alb, tipografie serif fină, un singur accent cromatic (sage green, dusty rose, lavender). Funcționează perfect pentru botezuri cu estetică modernă și spații luminoase. Textul e aerisit, hierarhia vizuală e clară.</p>
<p><strong>Potrivit pentru:</strong> botezuri de primăvară/vară, spații cu multă lumină naturală, părinți cu gust minimalist.</p>

<h3>2. Floral acuarelă</h3>
<p>Ilustrații florale handmade-style în colțuri sau ca bordură. Culorile sunt desaturate — nu florile vii din clipart-urile anilor 2000, ci variante mai artistice, aproape botanice. Roz, praf de stele, verde muschi.</p>
<p><strong>Potrivit pentru:</strong> botezuri în grădină, locații rustice, mame care apreciază handmade.</p>

<h3>3. Tipografie display cu accent auriu</h3>
<p>Un font serif mare, dramatic, pentru prenumele copilului, cu detalii subtile în auriu. Elegant, sofisticat, atemporal. Merge indiferent de sezon.</p>
<p><strong>Potrivit pentru:</strong> botezuri în restaurante sau locații de lux, părinți care preferă clasicul.</p>

<h3>4. Ilustrație personalizată</h3>
<p>O ilustrație a copilului sau o scenă tematică (animale, natură, stele). Necesită puțin mai mult timp de setup, dar rezultatul e unic și devine amintire de sine stătătoare.</p>

<h2>Cum alegi template-ul potrivit</h2>
<p>Trei întrebări care te ajută să decizi rapid:</p>
<ol>
  <li><strong>Cum arată locația botezului?</strong> — Un restaurant clasic cere altceva față de o grădină privată.</li>
  <li><strong>Ce stil ai pe Instagram sau în casă?</strong> — Invitația ar trebui să reflecte estetica ta generală.</li>
  <li><strong>Cine sunt invitații?</strong> — Dacă sunt mulți bunici și persoane mai în vârstă, evită designurile ultra-minimaliste care pot părea reci.</li>
</ol>

<h2>Ce include o invitație digitală de botez completă</h2>
<p>Dincolo de design, o invitație digitală pentru botez ar trebui să aibă:</p>
<ul>
  <li>Data, ora și locația cu hartă integrată</li>
  <li>Formular RSVP cu câmp pentru număr de persoane și restricții alimentare</li>
  <li>Programul zilei (botez la biserică + petrecere)</li>
  <li>Opțional: wishlist sau dar digital pentru cei care întreabă ce să aducă</li>
  <li>Galerie foto activă după eveniment</li>
</ul>
<p>Template-urile Fiori Uniti includ toate aceste secțiuni — editezi textul și culorile, fără să construiești nimic de la zero.</p>""",
        "publicat": True,
        "featured": False,
    },
    {
        "titlu": "Planul mesei la nuntă — ghid complet",
        "slug": "planul-mesei-la-nunta-ghid-complet",
        "categorie": "organizare",
        "excerpt": (
            "Repartizarea invitaților la mese este unul dintre cele mai complexe puzzle-uri din organizarea nunții. "
            "Cine stă cu cine, câte persoane per masă, cum eviți conflictele familiale — ghid practic cu pași clari."
        ),
        "continut_html": """<h2>De ce planul mesei îți ia atât de mult timp</h2>
<p>Spre deosebire de alte detalii ale nunții, planul mesei are o complexitate combinatorică: trebuie să ții cont simultan de relații (cine se cunoaște, cine nu se suportă), de vârstă (bunicii nu se simt bine la masa cu 20-arii), de mobilitate (cine are nevoie să fie aproape de ieșire), și de capriciile proprii ale fiecărei familii.</p>
<p>Media de timp petrecut de cupluri pe planul mesei: <strong>4–8 ore</strong>. Cu un sistem bun, poți reduce asta la 1–2 ore.</p>

<h2>Pasul 1 — Lista consolidată a invitaților</h2>
<p>Înainte să gândești la mese, ai nevoie de lista finală confirmată. Nu lista de invitați inițiali — lista celor care au confirmat că vin, cu numărul exact de persoane.</p>
<p>Din RSVP-ul digital al Fiori Uniti poți exporta această listă în CSV cu un click. Asta e baza de pornire.</p>

<h2>Pasul 2 — Definește mesele disponibile</h2>
<p>De la restaurant sau sală primești un plan al meselor (sau îl creezi tu). Notează pentru fiecare masă:</p>
<ul>
  <li>Capacitate maximă (10 persoane, 8 persoane etc.)</li>
  <li>Poziția în sală (aproape de scenă, de ieșire, de bucătărie)</li>
  <li>Specificații speciale (masa VIP, masa copiilor)</li>
</ul>

<h2>Pasul 3 — Grupează invitații natural</h2>
<p>Înainte să repartizezi pe mese, grupează invitații în „clustere naturale":</p>
<ul>
  <li>Familia miresei (părinți, frați, bunici)</li>
  <li>Familia mirelui</li>
  <li>Prietenii comuni de liceu / facultate</li>
  <li>Colegii de muncă ai miresei</li>
  <li>Colegii de muncă ai mirelui</li>
  <li>Vecinii / prietenii părinților</li>
  <li>Copiii (dacă sunt mulți, o masă separată cu animator)</li>
</ul>

<h2>Reguli practice pentru repartizare</h2>
<ol>
  <li><strong>Masa mirilor</strong> — voi, nașii, martorii și eventual frații. Nu mai mult de 8–10 persoane.</li>
  <li><strong>Părinții</strong> — câte o masă separată pentru fiecare familie, dacă există tensiuni. Dacă se înțeleg bine, pot fi împreună.</li>
  <li><strong>Bunicii</strong> — aproape de ieșire (baie), departe de boxe, cu oameni de vârsta lor.</li>
  <li><strong>Copiii</strong> — departe de masa mirilor (zgomot), cu un adult responsabil la fiecare masă.</li>
  <li><strong>Persoanele singure</strong> — nu le pune la o masă de cupluri. Fie le grupezi împreună, fie le intercalezi strategic cu oameni sociabili.</li>
</ol>

<h2>Cum gestionezi schimbările de ultim moment</h2>
<p>Invariabil, cu 3–5 zile înainte vor apărea anulări sau adăugări de ultim moment. Sfatul practic: <strong>lasă 1–2 locuri libere la 2–3 mese strategice</strong>, nu planifica la capacitate maximă 100%.</p>
<p>Dacă ai folosit un tool digital pentru plan (nu hârtie), modificarea e instantanee. Dacă ai totul pe hârtie sau în Excel, orice schimbare necesită cascade de ajustări.</p>

<h2>Documentul final pentru restaurant</h2>
<p>Cu o zi înainte, trimite restaurantului un document clar cu:</p>
<ul>
  <li>Număr total de persoane confirmate</li>
  <li>Plan pe mese (Masa 1: Popescu Ion, Popescu Maria...)</li>
  <li>Restricții alimentare per masă (vegetarieni, alergii)</li>
  <li>Orice cerințe speciale (scaun înalt pentru copil, scaun cu rotile etc.)</li>
</ul>""",
        "publicat": True,
        "featured": False,
    },
]


def seed_articles(apps, schema_editor):
    ArticolBlog = apps.get_model("core", "ArticolBlog")
    for data in ARTICLES:
        ArticolBlog.objects.get_or_create(
            slug=data["slug"],
            defaults={k: v for k, v in data.items() if k != "slug"},
        )


def unseed_articles(apps, schema_editor):
    ArticolBlog = apps.get_model("core", "ArticolBlog")
    slugs = [a["slug"] for a in ARTICLES]
    ArticolBlog.objects.filter(slug__in=slugs).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0039_articolblog"),
    ]

    operations = [
        migrations.RunPython(seed_articles, reverse_code=unseed_articles),
    ]
