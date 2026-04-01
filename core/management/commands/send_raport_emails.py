"""
Management command: trimite email raport post-eveniment la organizatorii
evenimentelor care au avut loc în urmă cu ~24h.

Rulare manuală:
    python manage.py send_raport_emails

Rulare automată via cron (zilnic la ora 10:00):
    0 10 * * * /path/to/venv/bin/python /path/to/manage.py send_raport_emails

Rulare cu opțiuni:
    python manage.py send_raport_emails --dry-run
    python manage.py send_raport_emails --days-ago 1
"""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

User = get_user_model()


class Command(BaseCommand):
    help = "Trimite email raport post-eveniment la 24h după data evenimentului."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Simulează trimiterea fără a trimite efectiv email-uri.",
        )
        parser.add_argument(
            "--days-ago",
            type=int,
            default=1,
            help="Numărul de zile în urmă față de azi (default: 1).",
        )

    def handle(self, *args, **options):
        from core.models import Invitatie
        from core.emails import send_raport_post_eveniment

        dry_run = options["dry_run"]
        days_ago = options["days_ago"]

        target_date = (timezone.now() - timedelta(days=days_ago)).date()

        invitations = Invitatie.objects.filter(
            data_nunti=target_date
        ).select_related("owner")

        self.stdout.write(
            f"[send_raport_emails] Data țintă: {target_date} | "
            f"Evenimente găsite: {invitations.count()} | "
            f"{'DRY RUN' if dry_run else 'LIVE'}"
        )

        sent = 0
        skipped = 0

        for inv in invitations:
            owner = inv.owner
            if not owner or not owner.email:
                self.stdout.write(f"  SKIP {inv} — owner fără email")
                skipped += 1
                continue

            self.stdout.write(f"  → {inv.titlu_eveniment or str(inv.id)} → {owner.email}")

            if not dry_run:
                ok = send_raport_post_eveniment(inv, owner)
                if ok:
                    sent += 1
                else:
                    self.stdout.write(self.style.WARNING(f"    EROARE trimitere email pentru {inv}"))
                    skipped += 1
            else:
                sent += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"[send_raport_emails] Done. Trimis: {sent} | Sărit: {skipped}"
            )
        )
