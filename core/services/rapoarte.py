"""Servicii: raportul de după nuntă — notificare in-app + email cu raportul și oferta de galerie.

Rulat zilnic de Celery beat (core.tasks.rapoarte_post_eveniment, 10:00) sau manual
(`python manage.py send_raport_emails [--dry-run] [--days-ago N]`).

- Doar invitațiile PUBLICATE, cu data exactă a nunții, la 1–2 zile după ea (fereastra de 2 zile: dacă o rulare
  pică, a doua zi se mai încearcă).
- O singură dată per invitație (`Invitatie.raport_trimis_la`, marcat în aceeași tranzacție cu notificarea; emailul
  pleacă după commit, prin Celery, cu reîncercare).
- Oferta de galerie (services/oferte.py): add-on pe Esențial, „Upgrade la Premium” pe Complet, nimic dacă o are.
"""
import logging
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

logger = logging.getLogger(__name__)

FEREASTRA_ZILE = (1, 2)  # trimis la 1–2 zile după nuntă


def _candidate(days_ago):
    from core.models import Invitatie
    azi = timezone.localdate()
    if days_ago is not None:  # comanda manuală: o zi anume
        zile = {"data_nunti": azi - timedelta(days=days_ago)}
    else:
        zile = {"data_nunti__gte": azi - timedelta(days=FEREASTRA_ZILE[1]),
                "data_nunti__lte": azi - timedelta(days=FEREASTRA_ZILE[0])}
    return (Invitatie.objects.filter(publicata_la__isnull=False, raport_trimis_la__isnull=True, **zile)
            .select_related("owner").order_by("data_nunti"))


def _trimite_una(inv) -> bool:
    """Notificare + marcaj + email programat după commit. False dacă între timp a fost deja trimis."""
    from core.models import Invitatie
    from core.notificari import notifica_raport_eveniment
    from core.tasks import email_raport_post_eveniment, programeaza
    with transaction.atomic():
        blocata = Invitatie.objects.select_for_update().filter(pk=inv.pk, raport_trimis_la__isnull=True).first()
        if blocata is None:  # o altă rulare l-a trimis deja
            return False
        notifica_raport_eveniment(blocata, blocata.owner)
        blocata.raport_trimis_la = timezone.now()
        blocata.save(update_fields=["raport_trimis_la"])
        programeaza(email_raport_post_eveniment, blocata.pk)
    return True


def trimite_rapoarte(days_ago: int | None = None, dry_run: bool = False, scrie=None) -> dict:
    scrie = scrie or (lambda _mesaj: None)
    invitatii = list(_candidate(days_ago))
    scrie(f"[raport] Evenimente găsite: {len(invitatii)} | {'DRY RUN' if dry_run else 'LIVE'}")
    rezultat = {"trimise": 0, "sarite": 0}
    for inv in invitatii:
        if not inv.owner:
            scrie(f"  SKIP {inv.pk} — fără owner")
            rezultat["sarite"] += 1
            continue
        if dry_run:
            scrie(f"  [DRY] {inv.pk}")
            rezultat["trimise"] += 1
            continue
        try:
            rezultat["trimise" if _trimite_una(inv) else "sarite"] += 1
        except Exception:  # o invitație cu probleme nu oprește restul; mâine se reîncearcă (fereastra de 2 zile)
            logger.exception("Raport post-eveniment eșuat (invitație %s)", inv.pk)
            rezultat["sarite"] += 1
    scrie(f"[raport] Gata. Trimise: {rezultat['trimise']} | Sărite: {rezultat['sarite']}")
    return rezultat
