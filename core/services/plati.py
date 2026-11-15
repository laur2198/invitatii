"""Servicii: plăți — confirmarea unei plăți Stripe (webhook)."""
import logging

from django.db import transaction

from core.models import Purchase

logger = logging.getLogger("stripe")


def confirma_plata(purchase_id, payment_intent: str) -> None:
    """Marchează plata ca achitată și trimite bonul o singură dată (Stripe poate retrimite evenimentul)."""
    try:
        with transaction.atomic():
            purchase = Purchase.objects.select_for_update().get(id=purchase_id)
            if purchase.status != Purchase.STATUS_PAID:
                purchase.mark_paid(payment_intent)
            if not purchase.receipt_sent and purchase.user_id:
                from core.notificari import notifica_plata_confirmata
                notifica_plata_confirmata(purchase, purchase.user)
                purchase.receipt_sent = True
                purchase.save(update_fields=["receipt_sent"])
    except (Purchase.DoesNotExist, ValueError):
        logger.error("Webhook: Purchase %s not found", purchase_id)
