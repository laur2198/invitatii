"""
Management command: genereaza_mapa
Generează MAPA.md (harta rutelor, view-urilor, template-urilor și modelelor).
Secțiunea „Note” dintr-un MAPA.md existent e păstrată.

Utilizare:
    python manage.py genereaza_mapa
    python manage.py genereaza_mapa --output /tmp/MAPA.md
"""
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from core.services.mapa import genereaza


class Command(BaseCommand):
    help = "Generează MAPA.md — harta proiectului (rute, view-uri, template-uri, modele)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--output", default=str(Path(settings.BASE_DIR) / "MAPA.md"),
            help="Fișierul generat (implicit MAPA.md din rădăcina proiectului).",
        )

    def handle(self, *args, **options):
        tinta = Path(options["output"])
        existent = tinta.read_text(encoding="utf-8") if tinta.exists() else ""
        continut, sumar = genereaza(settings.BASE_DIR, existent)
        tinta.write_text(continut, encoding="utf-8")
        self.stdout.write(self.style.SUCCESS(f"MAPA scrisă în {tinta}"))
        for eticheta, numar in sumar.items():
            stil = self.style.WARNING if numar and eticheta != "rute" else str
            self.stdout.write(stil(f"  {eticheta}: {numar}"))
