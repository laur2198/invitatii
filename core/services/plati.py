"""Servicii: plăți — confirmarea unei plăți Stripe (webhook)."""
import logging

from django.db import transaction

from core.models import Purchase

logger = logging.getLogger("stripe")


def trimite_bon(purchase) -> None:
    """Notificarea in-app + emailul de confirmare a plății. Emailul pleacă după commit-ul tranzacției
    (dacă plata e anulată de un rollback, nu se trimite nimic)."""
    from core.emails import send_payment_receipt
    from core.notificari import notifica_plata_confirmata
    if not purchase.user_id:
        return
    notifica_plata_confirmata(purchase, purchase.user)
    transaction.on_commit(lambda: send_payment_receipt(purchase, purchase.user))


def confirma_plata(purchase_id, payment_intent: str) -> None:
    """Marchează plata ca achitată și trimite bonul o singură dată (Stripe poate retrimite evenimentul;
    pagina de succes și webhook-ul pot ajunge amândouă aici)."""
    try:
        with transaction.atomic():
            purchase = Purchase.objects.select_for_update().get(id=purchase_id)
            if purchase.status != Purchase.STATUS_PAID:
                purchase.mark_paid(payment_intent)
            if not purchase.receipt_sent and purchase.user_id:
                trimite_bon(purchase)
                purchase.receipt_sent = True
                purchase.save(update_fields=["receipt_sent"])
    except (Purchase.DoesNotExist, ValueError):
        logger.error("Webhook: Purchase %s not found", purchase_id)
