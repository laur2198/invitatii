"""Servicii: plăți — confirmarea unei plăți Stripe, evenimentele webhook (idempotente), liniile de checkout."""
import logging

from django.db import IntegrityError, transaction

from core.models import EvenimentStripe, Purchase

logger = logging.getLogger("stripe")


def trimite_bon(purchase) -> None:
    """Notificarea in-app + emailul de confirmare a plății. Emailul pleacă după commit-ul tranzacției
    (dacă plata e anulată de un rollback, nu se trimite nimic)."""
    from core.notificari import notifica_plata_confirmata
    from core.tasks import email_bon_plata, programeaza
    if not purchase.user_id:
        return
    notifica_plata_confirmata(purchase, purchase.user)
    programeaza(email_bon_plata, purchase.pk)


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


def linii_checkout(oferta) -> list[dict]:
    """Liniile sesiunii Stripe. Prețul configurat în Stripe se folosește doar pentru un pachet la preț întreg;
    upgrade-ul (diferența) și add-on-ul au preț calculat."""
    plan = oferta.plan
    if oferta.tip == Purchase.TIP_PACHET and plan.stripe_price_id and oferta.pret == plan.price:
        return [{"price": plan.stripe_price_id, "quantity": 1}]
    return [{
        "price_data": {
            "currency": plan.currency.lower(),
            "unit_amount": int(oferta.pret * 100),
            "product_data": {"name": f"Fiori Uniti — {oferta.eticheta}"},
        },
        "quantity": 1,
    }]


def _sesiune_platita(sesiune: dict) -> None:
    purchase_id = (sesiune.get("metadata") or {}).get("purchase_id")
    if purchase_id and sesiune.get("payment_status") == "paid":
        confirma_plata(purchase_id, sesiune.get("payment_intent") or "")


def _sesiune_expirata(sesiune: dict) -> None:
    purchase_id = (sesiune.get("metadata") or {}).get("purchase_id")
    if purchase_id:
        Purchase.objects.filter(pk=purchase_id, status=Purchase.STATUS_PENDING).update(
            status=Purchase.STATUS_FAILED)


PROCESATOARE = {
    "checkout.session.completed": _sesiune_platita,
    "checkout.session.expired": _sesiune_expirata,
}


def proceseaza_eveniment(eveniment: dict) -> bool:
    """Procesează un eveniment Stripe o singură dată. False = deja primit (Stripe l-a retrimis).

    Evenimentul se înregistrează în ACEEAȘI tranzacție cu procesarea: dacă procesarea pică, înregistrarea se
    anulează și Stripe poate retrimite; dacă reușește, o retrimitere nu mai schimbă nimic."""
    eveniment_id, tip = eveniment.get("id") or "", eveniment.get("type") or ""
    if not eveniment_id:
        return False
    with transaction.atomic():
        try:
            with transaction.atomic():  # savepoint: doar dublura evenimentului e „deja primit”
                EvenimentStripe.objects.create(id=eveniment_id, tip=tip)
        except IntegrityError:
            logger.info("Webhook Stripe: evenimentul %s a mai fost primit — ignorat", eveniment_id)
            return False
        procesator = PROCESATOARE.get(tip)
        if procesator:
            procesator(eveniment.get("data", {}).get("object", {}))
    return True
