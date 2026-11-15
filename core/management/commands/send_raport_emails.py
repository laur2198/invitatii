"""
Management command: creaza notificare raport post-eveniment pentru organizatorii
evenimentelor care au avut loc în urmă cu ~24h.

Rulare manuală:
    python manage.py send_raport_emails

Rulare automată via cron (zilnic la ora 10:00):
    0 10 * * * /path/to/venv/bin/python /path/to/manage.py send_raport_emails

Rulare cu opțiuni:
    python manage.py send_raport_emails --dry-run
    python manage.py send_raport_emails --days-ago 1
"""
import logging
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

logger = logging.getLogger(__name__)

User = get_user_model()


class Command(BaseCommand):
    help = "Creează notificare raport post-eveniment la 24h după data evenimentului."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Simulează fără a crea efectiv notificări.",
        )
        parser.add_argument(
            "--days-ago",
            type=int,
            default=1,
            help="Numărul de zile în urmă față de azi (default: 1).",
        )

    def handle(self, *args, **options):
        from core.models import Invitatie
        from core.notificari import notifica_raport_eveniment

        dry_run = options["dry_run"]
        days_ago = options["days_ago"]

        target_date = (timezone.now() - timedelta(days=days_ago)).date()

        invitations = Invitatie.objects.filter(
            data_nunti=target_date
        ).select_related("owner")

        self.stdout.write(
            f"[raport_notificari] Data țintă: {target_date} | "
            f"Evenimente găsite: {invitations.count()} | "
            f"{'DRY RUN' if dry_run else 'LIVE'}"
        )

        sent = 0
        skipped = 0

        for inv in invitations:
            owner = inv.owner
            if not owner:
                self.stdout.write(f"  SKIP {inv} — fără owner")
                skipped += 1
                continue

            self.stdout.write(f"  [OK] {inv.titlu_eveniment or str(inv.id)} -> {owner.username}")

            if not dry_run:
                try:
                    notifica_raport_eveniment(inv, owner)
                    sent += 1
                except Exception as exc:  # o invitație cu probleme nu oprește restul trimiterilor
                    logger.exception("Raport post-eveniment eșuat (invitație %s)", inv.pk)
                    self.stdout.write(self.style.WARNING(f"    EROARE notificare pentru {inv}: {exc}"))
                    skipped += 1
            else:
                sent += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"[raport_notificari] Done. Notificări: {sent} | Sărit: {skipped}"
            )
        )
