"""Contul demo: o nuntă completă pentru prezentări și testare manuală. Doar cu DEBUG=True.

    python manage.py creeaza_cont_demo            # creează (refuză dacă există deja)
    python manage.py creeaza_cont_demo --reset    # șterge contul demo și îl creează din nou

Parola e nouă la fiecare rulare și se afișează la final.
"""
from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.urls import reverse

from core.services import cont_demo

EMAIL_IMPLICIT = "demo@fioriuniti.local"


class Command(BaseCommand):
    help = ("Creează contul demo (DEBUG=True): invitație publicată cu Premium, 30 de invitați, buget, "
            "checklist, mese, poze")

    def add_arguments(self, parser):
        parser.add_argument("--email", default=EMAIL_IMPLICIT)
        parser.add_argument("--reset", action="store_true", help="șterge contul demo existent și îl recreează")

    def handle(self, *args, email, reset, **options):
        if not settings.DEBUG:
            raise CommandError("creeaza_cont_demo rulează doar cu DEBUG=True (dezvoltare): creează un cont cu parolă "
                               "afișată și o plată falsă.")
        if reset and cont_demo.sterge_cont(email):
            self.stdout.write("Contul demo vechi a fost șters.")
        elif User.objects.filter(email__iexact=email).exists():
            raise CommandError(f"Contul {email} există deja. Folosiți --reset ca să-l recreați.")

        parola = cont_demo.parola_noua()
        rezultat = cont_demo.creeaza(email, parola)
        self._afiseaza(email, parola, rezultat)

    def _afiseaza(self, email, parola, rezultat):
        site = settings.SITE_URL.rstrip("/")
        slug = rezultat["invitatie"].link_personalizat
        linkuri = {
            "Login": reverse("login"),
            "Dashboard": reverse("dashboard"),
            "Invitația publică": reverse("inv_publica", kwargs={"slug_or_id": slug}),
            "Galeria publică": reverse("galerie_publica", kwargs={"slug_or_id": slug}),
            "Răspunsuri": reverse("raspunsurile_mele"),
            "Plăți (Premium)": reverse("plati"),
        }
        self.stdout.write(self.style.SUCCESS("\n=== CONT DEMO GATA ==="))
        self.stdout.write(f"  Email : {email}")
        self.stdout.write(f"  Parolă: {parola}")
        self.stdout.write(f"  Invitați: {rezultat['invitati']} · sarcini în checklist: {rezultat['sarcini']} · "
                          f"poze în galerie: {rezultat['poze']}")
        for nume, cale in linkuri.items():
            self.stdout.write(f"  {nume:<18} {site}{cale}")
