"""Servicii: raportul post-eveniment (notificare in-app la organizator, a doua zi după eveniment).

Rulat zilnic de Celery beat (core.tasks.rapoarte_post_eveniment) sau manual
(`python manage.py send_raport_emails [--dry-run] [--days-ago N]`).
Emailul cu raportul (emails.send_raport_post_eveniment) se conectează în S7, cu oferta de galerie.
"""
import logging
from datetime import timedelta

from django.utils import timezone

logger = logging.getLogger(__name__)


def trimite_rapoarte(days_ago: int = 1, dry_run: bool = False, scrie=None) -> dict:
    from core.models import Invitatie
    from core.notificari import notifica_raport_eveniment

    scrie = scrie or (lambda _mesaj: None)
    data_tinta = (timezone.now() - timedelta(days=days_ago)).date()
    invitatii = Invitatie.objects.filter(data_nunti=data_tinta).select_related("owner")
    scrie(f"[raport_notificari] Data țintă: {data_tinta} | Evenimente găsite: {invitatii.count()} | "
          f"{'DRY RUN' if dry_run else 'LIVE'}")
    rezultat = {"trimise": 0, "sarite": 0}
    for inv in invitatii:
        if not inv.owner:
            scrie(f"  SKIP {inv} — fără owner")
            rezultat["sarite"] += 1
            continue
        scrie(f"  [OK] {inv.titlu_eveniment or str(inv.id)}")
        if dry_run:
            rezultat["trimise"] += 1
            continue
        try:
            notifica_raport_eveniment(inv, inv.owner)
            rezultat["trimise"] += 1
        except Exception:  # o invitație cu probleme nu oprește restul trimiterilor
            logger.exception("Raport post-eveniment eșuat (invitație %s)", inv.pk)
            rezultat["sarite"] += 1
    scrie(f"[raport_notificari] Done. Notificări: {rezultat['trimise']} | Sărit: {rezultat['sarite']}")
    return rezultat
