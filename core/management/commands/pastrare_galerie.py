"""
Păstrarea galeriei (12 luni de la nuntă), manual. Automat: Celery beat (core.tasks.pastrare_galerie, zilnic 05:40).

Utilizare:
    python manage.py pastrare_galerie --dry-run          # ce s-ar trimite / marca / șterge, fără nicio schimbare
    python manage.py pastrare_galerie --limita 50        # după o alertă Sentry verificată: limită mai mare
    python manage.py pastrare_galerie --restaureaza <ID> # în perioada de grație: media marcată redevine vizibilă
"""
from django.core.management.base import BaseCommand, CommandError

from core.models import Invitatie
from core.services import pastrare_galerie


class Command(BaseCommand):
    help = "Remindere, marcare și ștergere pentru galeriile mai vechi de 12 luni de la nuntă."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Doar listează; nu schimbă nimic.")
        parser.add_argument("--limita", type=int, default=pastrare_galerie.LIMITA_PE_RULARE,
                            help=f"Invitații pe etapă (implicit {pastrare_galerie.LIMITA_PE_RULARE}).")
        parser.add_argument("--restaureaza", metavar="ID", help="ID-ul invitației de restaurat (perioada de grație).")

    def handle(self, *args, **options):
        if options["restaureaza"]:
            inv = Invitatie.all_objects.filter(pk=options["restaureaza"]).first()
            if inv is None:
                raise CommandError("Invitația nu există.")
            if not pastrare_galerie.restaureaza(inv):
                raise CommandError("Galeria nu e marcată (sau a fost deja ștearsă).")
            self.stdout.write(self.style.SUCCESS("Restaurată. Reminderele pornesc din nou de la zero."))
            return
        rezultat = pastrare_galerie.ruleaza(limita=options["limita"], dry_run=options["dry_run"],
                                            scrie=self.stdout.write)
        self.stdout.write(f"{'[DRY RUN] ' if options['dry_run'] else ''}{rezultat}")
