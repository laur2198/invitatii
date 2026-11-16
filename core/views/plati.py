"""
Billing views: pricing page, Stripe checkout/webhook/success/cancel, payment history, invoice.
"""
import json
import logging as _logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from core.models import Invitatie, Plan, Purchase
from core.services import pachete
from core.services.parametri import uuid_valid
from core.services.plati import confirma_plata, trimite_bon
from core.services.utilizator import nume_afisat
from core.services.verificare_email import poate_plati, trimite_verificare

_stripe_logger = _logging.getLogger("stripe")


def _get_stripe():
    import stripe
    from django.conf import settings
    stripe.api_key = settings.STRIPE_SECRET_KEY
    return stripe


def _invitatii_proprii(request):
    if not request.user.is_authenticated:
        return Invitatie.objects.none()
    return Invitatie.objects.filter(owner=request.user).order_by("-created_at")


def preturi_viewer(request):
    """B76: pachetul se cumpără pentru o invitație — ?inv= (a userului), altfel singura lui invitație,
    altfel userul alege din listă."""
    plans = Plan.objects.filter(is_active=True).order_by("order")
    proprii = _invitatii_proprii(request)
    inv_id = uuid_valid(request.GET.get("inv"))
    invitatie = proprii.filter(id=inv_id).first() if inv_id else None
    if invitatie is None and proprii.count() == 1:
        invitatie = proprii.first()
    return render(request, "preturi.html", {
        "plans": plans,
        "invitatie_aleasa": invitatie,
        "invitatii_proprii": proprii if invitatie is None else [],
        "pachet_curent": pachete.drepturi(invitatie).pachet if invitatie else "",
        "sidebar_active": "",
    })


def _refuz_checkout(plan, invitatie):
    """B76 + B12: motivul pentru care nu se poate cumpăra planul pentru invitație, sau None."""
    if invitatie is None:
        return "Alegeți invitația pentru care cumpărați pachetul."
    d = pachete.drepturi(invitatie)
    if plan.slug == Plan.SLUG_GALERIE:
        if d.are(pachete.GALERIE):
            return "Invitația are deja galeria inclusă."
        if not d.are(pachete.PUBLICARE):
            return "Add-on-ul Galerie se adaugă la pachetul Esențial sau Complet."
        return None
    curent = Plan.objects.filter(slug=d.pachet).first()
    if curent and (curent.order, curent.price) >= (plan.order, plan.price):
        return f"Invitația are deja pachetul {curent.name}."
    return None


@login_required
@require_POST
def stripe_create_checkout(request):
    """Crează o sesiune Stripe Checkout pentru un plan."""
    plan_slug = request.POST.get("plan_slug", "").strip()
    inv_id = uuid_valid(request.POST.get("inv_id"))  # B67: id invalid → ignorat, nu 500

    if not poate_plati(request.user):  # S2: emailul confirmat e obligatoriu înainte de plată
        trimis = trimite_verificare(request, request.user)
        messages.warning(request, "Confirmă-ți adresa de email înainte de plată."
                         + (" Ți-am trimis linkul de confirmare." if trimis else ""))
        return redirect("preturi")

    plan = Plan.objects.filter(slug=plan_slug, is_active=True).first()
    if not plan:
        messages.error(request, "Pachetul selectat nu există.")
        return redirect("preturi")

    invitation = Invitatie.objects.filter(id=inv_id, owner=request.user).first() if inv_id else None
    refuz = _refuz_checkout(plan, invitation)
    if refuz:
        messages.error(request, refuz)
        return redirect(f"{reverse('preturi')}?inv={invitation.id}" if invitation else "preturi")

    # Crează Purchase pending
    purchase = Purchase.objects.create(
        user=request.user,
        client_nume=nume_afisat(request.user),
        client_email=request.user.email,
        plan=plan,
        invitation=invitation,
        status=Purchase.STATUS_PENDING,
        amount=plan.price,
        currency=plan.currency,
    )

    stripe = _get_stripe()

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
                reverse("stripe_success") + "?session_id={CHECKOUT_SESSION_ID}"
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
        _stripe_logger.exception("Stripe checkout error: %s", exc)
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
                    confirma_plata(purchase.pk, session.payment_intent or "")
                    purchase.refresh_from_db()
            except Exception as exc:
                _stripe_logger.exception("Stripe success verify error: %s", exc)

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
    webhook_secret = settings.STRIPE_WEBHOOK_SECRET
    if not webhook_secret:
        # B65: cu secretul gol, semnătura HMAC poate fi calculată de oricine.
        _stripe_logger.error("Stripe webhook refuzat: STRIPE_WEBHOOK_SECRET nu e configurat")
        return HttpResponse(status=400)

    stripe = _get_stripe()
    sig_header = request.META.get("HTTP_STRIPE_SIGNATURE", "")
    try:
        stripe.Webhook.construct_event(request.body, sig_header, webhook_secret)
    except (ValueError, stripe.error.SignatureVerificationError) as exc:
        _stripe_logger.warning("Stripe webhook invalid: %s", exc)
        return HttpResponse(status=400)

    # B66: obiectele stripe>=14 nu mai au .get(); după verificarea semnăturii citim JSON-ul simplu.
    event = json.loads(request.body)
    if event.get("type") == "checkout.session.completed":
        session = event.get("data", {}).get("object", {})
        purchase_id = (session.get("metadata") or {}).get("purchase_id")
        if purchase_id and session.get("payment_status") == "paid":
            confirma_plata(purchase_id, session.get("payment_intent") or "")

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
            trimite_bon(purchase)
            purchase.receipt_sent = True
            purchase.save(update_fields=["receipt_sent"])
            messages.success(request, "Bonul a fost retrimis.")
        except Exception as exc:
            _stripe_logger.exception("Retrimite bon error: %s", exc)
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
        import io

        from xhtml2pdf import pisa
        pdf_buffer = io.BytesIO()
        pisa.CreatePDF(html, dest=pdf_buffer)
        pdf_buffer.seek(0)
        response = HttpResponse(pdf_buffer.read(), content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="factura-fioriuniti-{purchase.id}.pdf"'
        return response
    except Exception as exc:
        _stripe_logger.exception("PDF generation error: %s", exc)
        # Fallback: descarcă ca HTML
        response = HttpResponse(html, content_type="text/html")
        response["Content-Disposition"] = f'attachment; filename="factura-fioriuniti-{purchase.id}.html"'
        return response
