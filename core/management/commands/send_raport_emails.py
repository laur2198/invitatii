"""
Raportul post-eveniment, manual. Automat: Celery beat (core.tasks.rapoarte_post_eveniment, zilnic la 10:00).

Utilizare:
    python manage.py send_raport_emails
    python manage.py send_raport_emails --dry-run
    python manage.py send_raport_emails --days-ago 1
"""
from django.core.management.base import BaseCommand

from core.services.rapoarte import trimite_rapoarte


class Command(BaseCommand):
    help = "Creează notificare raport post-eveniment la 24h după data evenimentului."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Simulează fără a crea efectiv notificări.")
        parser.add_argument("--days-ago", type=int, default=1,
                            help="Numărul de zile în urmă față de azi (default: 1).")

    def handle(self, *args, **options):
        trimite_rapoarte(days_ago=options["days_ago"], dry_run=options["dry_run"], scrie=self.stdout.write)
