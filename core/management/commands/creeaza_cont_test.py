"""
Management command: creeaza_cont_test
Creeaza un cont de test cu o invitatie de nunta completata,
cu poze descarcate automat de pe Unsplash.

Credențialele vin din .env (fără valori implicite — comanda refuză să ruleze fără ele):
    CONT_TEST_USERNAME=...
    CONT_TEST_PAROLA=...

Utilizare:
    python manage.py creeaza_cont_test
    python manage.py creeaza_cont_test --reset
"""
import ssl
import urllib.request
from datetime import date, timedelta
from pathlib import Path

import certifi
from decouple import config
from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.utils.text import slugify

from core.models import Invitatie, Templates

MEDIA = Path(settings.MEDIA_ROOT)


def _credentiale():
    """(username, parolă) din .env; refuză să continue dacă lipsesc."""
    username = config("CONT_TEST_USERNAME", default="").strip()
    parola = config("CONT_TEST_PAROLA", default="")
    if not username or not parola:
        raise CommandError(
            "Lipsesc CONT_TEST_USERNAME și/sau CONT_TEST_PAROLA în .env "
            "(vezi .env.example). Comanda nu are valori implicite."
        )
    return username, parola

# Unsplash photo IDs per slot (format: photo-XXXXX)
PHOTOS = {
    "cover/test_coperta.jpg":
        "https://images.unsplash.com/photo-1519741497674-4bb4e2b45148?w=1400&q=85&auto=format&fit=crop",
    "miri/mireasa/test_mireasa.jpg":
        "https://images.unsplash.com/photo-1594552072238-b8a33785b6cd?w=800&q=85&auto=format&fit=crop",
    "miri/mire/test_mire.jpg":
        "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=800&q=85&auto=format&fit=crop",
    "nasi/test_nasa.jpg":
        "https://images.unsplash.com/photo-1529636798458-92182e662485?w=800&q=85&auto=format&fit=crop",
    "nasi/test_nas.jpg":
        "https://images.unsplash.com/photo-1600180758890-6b94519a8ba6?w=800&q=85&auto=format&fit=crop",
    "parinti/mireasa/mama/test_mama_mireasa.jpg":
        "https://images.unsplash.com/photo-1544005313-94ddf0286df2?w=800&q=85&auto=format&fit=crop",
    "parinti/mireasa/tata/test_tata_mireasa.jpg":
        "https://images.unsplash.com/photo-1560250097-0b93528c311a?w=800&q=85&auto=format&fit=crop",
    "parinti/mire/mama/test_mama_mire.jpg":
        "https://images.unsplash.com/photo-1551836022-d5d88e9218df?w=800&q=85&auto=format&fit=crop",
    "parinti/mire/tata/test_tata_mire.jpg":
        "https://images.unsplash.com/photo-1472099645785-5658abf4ff4e?w=800&q=85&auto=format&fit=crop",
    "locatii/civila/test_primarie.jpg":
        "https://images.unsplash.com/photo-1486325212027-8081e485255e?w=1000&q=85&auto=format&fit=crop",
    "locatii/religioasa/test_biserica.jpg":
        "https://images.unsplash.com/photo-1519167758481-83f550bb49b3?w=1000&q=85&auto=format&fit=crop",
    "locatii/petrecere/test_restaurant.jpg":
        "https://images.unsplash.com/photo-1519225421980-715cb0215aed?w=1000&q=85&auto=format&fit=crop",
}

# Verificare SSL activă; certifi aduce CA-urile și pe Windows (unde lipseau).
_SSL_CTX = ssl.create_default_context(cafile=certifi.where())


def _download(url, dest_rel, stdout):
    dest = MEDIA / dest_rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 1000:
        stdout.write("    cache  " + dest_rel)
        return dest_rel
    try:
        # URL-urile sunt constante din acest fișier (poze demo), nu vin de la utilizator.
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})  # noqa: S310
        with urllib.request.urlopen(req, context=_SSL_CTX, timeout=15) as r:  # noqa: S310
            dest.write_bytes(r.read())
        stdout.write("    OK     " + dest_rel)
        return dest_rel
    except (OSError, ValueError) as e:  # rețea / SSL / URL invalid — poza e sărită
        stdout.write("    EROARE " + dest_rel + " : " + str(e))
        return ""


class Command(BaseCommand):
    help = "Creeaza contul de test (CONT_TEST_USERNAME din .env) + invitatie nunta cu poze Unsplash"

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true",
                            help="Sterge si recreeaza contul si invitatia")

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError(
                "creeaza_cont_test rulează doar cu DEBUG=True (dezvoltare). "
                "În producție ar putea suprascrie sau șterge (--reset) un cont real."
            )
        USERNAME, PASSWORD = _credentiale()
        SLUG = slugify(f"{USERNAME}-ana-mihai")

        # 1. Utilizator
        if options["reset"]:
            User.objects.filter(username=USERNAME).delete()
            self.stdout.write("  Cont vechi sters.")

        user, created = User.objects.get_or_create(username=USERNAME)
        user.set_password(PASSWORD)
        user.first_name = USERNAME.capitalize()
        user.email = f"{SLUG}@test.local"
        user.is_active = True
        user.save()
        self.stdout.write(
            self.style.SUCCESS("  Utilizator creat: " + USERNAME)
            if created else "  Utilizator existent - parola resetata."
        )

        # 2. Template
        template = (
            Templates.objects.filter(categorie="nunta", alias="belvedere_nocturn").first()
            or Templates.objects.filter(categorie="nunta").first()
        )
        sablon = template.template_url if template else "nunta_minimalist.html"

        # 3. Descarca poze
        self.stdout.write("\n  Descarc poze de pe Unsplash...")
        p = {}
        for dest_rel, url in PHOTOS.items():
            p[dest_rel] = _download(url, dest_rel, self.stdout)

        # 4. Invitatie
        if options["reset"]:
            Invitatie.objects.filter(owner=user).delete()

        inv = Invitatie.objects.filter(owner=user, link_personalizat=SLUG).first()
        if inv is None:
            inv = Invitatie(owner=user)
            inv.prenume_mireasa = "Ana"
            inv.nume_mireasa    = "Popescu"
            inv.prenume_mire    = "Mihai"
            inv.nume_mire       = "Ionescu"
            inv.intro_miri      = (
                "Cu inimile pline de bucurie si recunostinta, va invitam sa fiti "
                "alaturi de noi in ziua in care devenim o familie."
            )
            inv.gand_miri = (
                "Dragostea nu consta in a te uita unul la altul, "
                "ci in a privi impreuna in aceeasi directie."
            )
            inv.data_nunti        = date.today() + timedelta(days=120)
            inv.oras              = "Cluj-Napoca"
            inv.link_personalizat = SLUG
            inv.sablon            = sablon
            # Nasi
            inv.nume_nas   = "Andrei Pop"
            inv.nume_nasa  = "Ioana Pop"
            inv.gand_nasi  = (
                "Suntem onorati sa fim alaturi de voi in aceasta zi speciala "
                "si va dorim o casatorie plina de iubire si fericire."
            )
            # Parinti mireasa
            inv.nume_mama_mireasa    = "Maria Popescu"
            inv.nume_tata_mireasa    = "Ion Popescu"
            inv.gand_parinti_mireasa = (
                "Cu drag si emotie va asteptam sa impartasim aceasta zi de neuitat."
            )
            # Parinti mire
            inv.nume_mama_mire    = "Elena Ionescu"
            inv.nume_tata_mire    = "Gheorghe Ionescu"
            inv.gand_parinti_mire = (
                "Suntem recunoscatori pentru fiecare moment petrecut impreuna."
            )
            # Locatii
            inv.civila_nume_locatie  = "Primaria Cluj-Napoca"
            inv.civila_ora           = "11:00"
            inv.civila_link_maps     = "https://maps.google.com/?q=Primaria+Cluj-Napoca"
            inv.biserica_nume        = "Biserica Sf. Mihail Cluj-Napoca"
            inv.ora_biserica         = "13:00"
            inv.religioasa_link_maps = "https://maps.google.com/?q=Biserica+Sf.Mihail+Cluj"
            inv.locatie_eveniment    = "Grand Hotel Italia Cluj-Napoca"
            inv.ora_locatie          = "18:00"
            inv.petrecere_link_maps  = "https://maps.google.com/?q=Grand+Hotel+Italia+Cluj"
            # RSVP
            inv.rsvp_activ            = True
            inv.rsvp_deadline         = date.today() + timedelta(days=90)
            inv.total_guests_expected = 150
            inv.gallery_guest_message = (
                "Distribuie amintirile tale din aceasta zi speciala! "
                "Fotografiile tale vor face parte din amintirile noastre."
            )
            inv.gallery_auto_approve = True
            inv.is_public            = True
            inv.access_password      = ""

            # Atribuie pozele descarcate
            def _set(field, key):
                if p.get(key):
                    getattr(inv, field).name = p[key]

            _set("imagine_coperta",            "cover/test_coperta.jpg")
            _set("mireasa_poza",               "miri/mireasa/test_mireasa.jpg")
            _set("mire_poza",                  "miri/mire/test_mire.jpg")
            _set("nasa_poza",                  "nasi/test_nasa.jpg")
            _set("nas_poza",                   "nasi/test_nas.jpg")
            _set("parinti_mireasa_mama_poza",   "parinti/mireasa/mama/test_mama_mireasa.jpg")
            _set("parinti_mireasa_tata_poza",   "parinti/mireasa/tata/test_tata_mireasa.jpg")
            _set("parinti_mire_mama_poza",      "parinti/mire/mama/test_mama_mire.jpg")
            _set("parinti_mire_tata_poza",      "parinti/mire/tata/test_tata_mire.jpg")
            _set("civila_poza_locatie",         "locatii/civila/test_primarie.jpg")
            _set("religioasa_poza_locatie",     "locatii/religioasa/test_biserica.jpg")
            _set("petrecere_poza_locatie",      "locatii/petrecere/test_restaurant.jpg")

            inv.save()
            self.stdout.write(self.style.SUCCESS("\n  Invitatie creata cu toate pozele."))
        else:
            self.stdout.write("\n  Invitatie existenta - nu a fost modificata.")

        # 5. Raport
        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS("=================================="))
        self.stdout.write(self.style.SUCCESS("  CONT DE TEST GATA"))
        self.stdout.write(self.style.SUCCESS("=================================="))
        self.stdout.write("  URL login :  /login/")
        self.stdout.write("  Email     :  " + user.email + "  (login-ul se face cu emailul)")
        self.stdout.write("  Parola    :  (din CONT_TEST_PAROLA, .env)")
        self.stdout.write("  Template  :  " + sablon)
        self.stdout.write("  Invitatie :  /inv/" + SLUG + "/")
        self.stdout.write("  Data nunta:  " + str(inv.data_nunti))
        self.stdout.write(self.style.SUCCESS("=================================="))
