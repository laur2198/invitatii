"""
Billing views: pricing page, Stripe checkout/webhook/success/cancel, payment history, invoice.
"""
import logging as _logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.db import transaction
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from core.models import Invitatie, Plan, Purchase

_stripe_logger = _logging.getLogger("stripe")


def _get_stripe():
    import stripe
    from django.conf import settings
    stripe.api_key = settings.STRIPE_SECRET_KEY
    return stripe


def preturi_viewer(request):
    plans = Plan.objects.filter(is_active=True).order_by("order")
    return render(request, "preturi.html", {
        "plans": plans,
        "sidebar_active": "",
    })


@login_required
@require_POST
def stripe_create_checkout(request):
    """Crează o sesiune Stripe Checkout pentru un plan."""
    plan_slug = request.POST.get("plan_slug", "").strip()
    inv_id = request.POST.get("inv_id", "").strip()

    plan = Plan.objects.filter(slug=plan_slug, is_active=True).first()
    if not plan:
        messages.error(request, "Pachetul selectat nu există.")
        return redirect("preturi")

    invitation = None
    if inv_id:
        invitation = Invitatie.objects.filter(id=inv_id, owner=request.user).first()

    # Crează Purchase pending
    purchase = Purchase.objects.create(
        user=request.user,
        client_nume=request.user.get_full_name() or request.user.username,
        client_email=request.user.email,
        plan=plan,
        invitation=invitation,
        status=Purchase.STATUS_PENDING,
        amount=plan.price,
        currency=plan.currency,
    )

    stripe = _get_stripe()
    from django.conf import settings

    # Dacă planul are stripe_price_id configurat folosim acel price,
    # altfel creăm un price inline (util în dev înainte de a configura Stripe)
    if plan.stripe_price_id:
        line_items = [{"price": plan.stripe_price_id, "quantity": 1}]
    else:
        line_items = [{
            "price_data": {
                "currency": plan.currency.lower(),
                "unit_amount": int(plan.price * 100),
                "product_data": {"name": f"Fiori Uniti — {plan.name}"},
            },
            "quantity": 1,
        }]

    try:
        session = stripe.checkout.Session.create(
            payment_method_types=["card"],
            line_items=line_items,
            mode="payment",
            success_url=request.build_absolute_uri(
                reverse("stripe_success") + f"?session_id={{CHECKOUT_SESSION_ID}}"
            ),
            cancel_url=request.build_absolute_uri(reverse("stripe_cancel")),
            metadata={
                "purchase_id": str(purchase.id),
                "user_id": str(request.user.id),
                "plan_slug": plan.slug,
            },
            customer_email=request.user.email or None,
        )
        purchase.stripe_session_id = session.id
        purchase.save(update_fields=["stripe_session_id"])
        return redirect(session.url, permanent=False)
    except Exception as exc:
        _stripe_logger.error("Stripe checkout error: %s", exc)
        purchase.status = Purchase.STATUS_FAILED
        purchase.save(update_fields=["status"])
        messages.error(request, "Eroare la inițierea plății. Încearcă din nou.")
        return redirect("preturi")


@login_required
def stripe_success(request):
    session_id = request.GET.get("session_id", "")
    purchase = None
    if session_id:
        purchase = Purchase.objects.filter(
            stripe_session_id=session_id, user=request.user
        ).first()
        if purchase and purchase.status != Purchase.STATUS_PAID:
            # Verificare suplimentară prin Stripe API
            try:
                stripe = _get_stripe()
                session = stripe.checkout.Session.retrieve(session_id)
                if session.payment_status == "paid":
                    with transaction.atomic():
                        purchase = Purchase.objects.select_for_update().get(pk=purchase.pk)
                        if purchase.status != Purchase.STATUS_PAID:
                            purchase.mark_paid(session.payment_intent or "")
                        if not purchase.receipt_sent:
                            from core.notificari import notifica_plata_confirmata
                            notifica_plata_confirmata(purchase, request.user)
                            purchase.receipt_sent = True
                            purchase.save(update_fields=["receipt_sent"])
            except Exception as exc:
                _stripe_logger.error("Stripe success verify error: %s", exc)

    return render(request, "plata/success.html", {
        "purchase": purchase,
        "plan": purchase.plan if purchase else None,
    })


def stripe_cancel(request):
    return render(request, "plata/cancel.html")


@csrf_exempt
@require_POST
def stripe_webhook(request):
    """Webhook Stripe — procesare evenimente de plată."""
    from django.conf import settings
    stripe = _get_stripe()
    payload = request.body
    sig_header = request.META.get("HTTP_STRIPE_SIGNATURE", "")
    webhook_secret = settings.STRIPE_WEBHOOK_SECRET

    try:
        event = stripe.Webhook.construct_event(payload, sig_header, webhook_secret)
    except (ValueError, stripe.error.SignatureVerificationError) as exc:
        _stripe_logger.warning("Stripe webhook invalid: %s", exc)
        return HttpResponse(status=400)

    if event["type"] == "checkout.session.completed":
        session = event["data"]["object"]
        purchase_id = session.get("metadata", {}).get("purchase_id")
        if purchase_id:
            try:
                with transaction.atomic():
                    purchase = Purchase.objects.select_for_update().get(id=purchase_id)
                    if purchase.status != Purchase.STATUS_PAID:
                        purchase.mark_paid(session.get("payment_intent", ""))
                    if not purchase.receipt_sent:
                        from django.contrib.auth import get_user_model
                        User = get_user_model()
                        user = User.objects.filter(id=purchase.user_id).first()
                        if user:
                            from core.notificari import notifica_plata_confirmata
                            notifica_plata_confirmata(purchase, user)
                            purchase.receipt_sent = True
                            purchase.save(update_fields=["receipt_sent"])
            except Purchase.DoesNotExist:
                _stripe_logger.error("Webhook: Purchase %s not found", purchase_id)

    return HttpResponse(status=200)


@login_required
def plati_viewer(request):
    purchases = Purchase.objects.filter(user=request.user).select_related("plan", "invitation")
    return render(request, "utilizator/plati.html", {
        "sidebar_active": "plati",
        "purchases": purchases,
    })


@login_required
@require_POST
def plati_retrimite_bon(request, purchase_id: int):
    purchase = get_object_or_404(Purchase, id=purchase_id, user=request.user)
    if purchase.status == Purchase.STATUS_PAID:
        try:
            from core.notificari import notifica_plata_confirmata
            notifica_plata_confirmata(purchase, request.user)
            purchase.receipt_sent = True
            purchase.save(update_fields=["receipt_sent"])
            messages.success(request, "Bonul a fost retrimis.")
        except Exception as exc:
            _stripe_logger.error("Retrimite bon error: %s", exc)
            messages.error(request, "Eroare la trimiterea bonului. Încearcă din nou.")
    return redirect("plati")


@login_required
def factura_download(request, purchase_id: int):
    purchase = get_object_or_404(Purchase, id=purchase_id, user=request.user)
    if purchase.status != Purchase.STATUS_PAID:
        raise Http404("Factura nu este disponibilă pentru plăți neconfirmate.")

    html = render(request, "plata/factura.html", {
        "purchase": purchase,
        "plan": purchase.plan,
        "user": request.user,
    }).content.decode("utf-8")

    try:
        from xhtml2pdf import pisa
        import io
        pdf_buffer = io.BytesIO()
        pisa.CreatePDF(html, dest=pdf_buffer)
        pdf_buffer.seek(0)
        response = HttpResponse(pdf_buffer.read(), content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="factura-fioriuniti-{purchase.id}.pdf"'
        return response
    except Exception as exc:
        _stripe_logger.error("PDF generation error: %s", exc)
        # Fallback: descarcă ca HTML
        response = HttpResponse(html, content_type="text/html")
        response["Content-Disposition"] = f'attachment; filename="factura-fioriuniti-{purchase.id}.html"'
        return response
