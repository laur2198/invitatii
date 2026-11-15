"""
Faza 7.4 — Dar digital (cadou bănesc prin Stripe Payment Intent).
"""
import json
import logging

from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from core.models import DarDigital, DaruriPrimite, Invitatie
from core.services.acces import _get_selected_event

logger = logging.getLogger("core")


def _get_stripe():
    import stripe
    from django.conf import settings
    stripe.api_key = settings.STRIPE_SECRET_KEY
    return stripe


def _get_invitation_public(slug_or_id):
    inv = Invitatie.objects.filter(link_personalizat=slug_or_id).first()
    if not inv:
        inv = get_object_or_404(Invitatie, id=slug_or_id)
    return inv


# ── Dashboard organizator ────────────────────────────────────────────────────

@login_required
def dar_digital_dashboard(request):
    inv, accessible, found = _get_selected_event(request)
    if not found or not inv:
        raise Http404

    config, _ = DarDigital.objects.get_or_create(invitation=inv)
    daruri = DaruriPrimite.objects.filter(invitation=inv)
    total_ron = sum(d.suma for d in daruri.filter(status=DaruriPrimite.STATUS_PAID))

    return render(request, "utilizator/dar_digital.html", {
        "invitation": inv,
        "available_invitations": accessible,
        "config": config,
        "daruri": daruri,
        "total_ron": total_ron,
        "current": "dar_digital",
    })


@login_required
@require_POST
def dar_digital_config_api(request):
    inv, accessible, found = _get_selected_event(request)
    if not found or not inv:
        return JsonResponse({"error": "Invitație invalidă"}, status=400)

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Date invalide"}, status=400)

    config, _ = DarDigital.objects.get_or_create(invitation=inv)
    if "activ" in data:
        config.activ = bool(data["activ"])
    if "mesaj_intro" in data:
        config.mesaj_intro = str(data["mesaj_intro"])[:500]
    if "sume_sugerate" in data:
        config.sume_sugerate = str(data["sume_sugerate"])[:200]
    if "moneda" in data and data["moneda"] in ("RON", "EUR", "USD"):
        config.moneda = data["moneda"]
    config.save()
    return JsonResponse({"ok": True, "activ": config.activ})


# ── Public — pagina de dar ────────────────────────────────────────────────────

def dar_digital_public(request, slug_or_id):
    inv = _get_invitation_public(slug_or_id)
    try:
        config = inv.dar_digital
    except DarDigital.DoesNotExist:
        config = None

    if not config or not config.activ:
        raise Http404("Modulul Dar Digital nu este activ.")

    return render(request, "public/dar_digital_public.html", {
        "invitation": inv,
        "config": config,
        "sume": config.sume_list,
    })


@require_POST
def dar_digital_create_intent(request, slug_or_id):
    """Crează Stripe Payment Intent și returnează client_secret."""
    inv = _get_invitation_public(slug_or_id)
    try:
        config = inv.dar_digital
    except DarDigital.DoesNotExist:
        return JsonResponse({"error": "Modul indisponibil"}, status=400)

    if not config.activ:
        return JsonResponse({"error": "Modul indisponibil"}, status=400)

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Date invalide"}, status=400)

    suma = data.get("suma")
    try:
        suma = int(float(str(suma)))
        if suma < 1 or suma > 50000:
            raise ValueError
    except (TypeError, ValueError):
        return JsonResponse({"error": "Sumă invalidă (1–50000 RON)"}, status=400)

    nume = (data.get("nume") or "").strip()
    email = (data.get("email") or "").strip()
    mesaj = (data.get("mesaj") or "").strip()[:500]

    if not nume:
        return JsonResponse({"error": "Numele este obligatoriu"}, status=400)

    # Moneda: RON → stripe folosește subunitate (bani) numai pentru anumite monede
    # Pentru RON stripe acceptă suma în unitați întregi (nu subunități)
    moneda = config.moneda.lower()
    # Stripe: RON este zero-decimal? Nu — RON se trimite în bani (x100)
    amount_in_subunits = suma * 100

    stripe = _get_stripe()
    try:
        intent_kwargs = dict(
            amount=amount_in_subunits,
            currency=moneda,
            description=f"Dar digital — {inv.titlu_eveniment or str(inv.id)}",
            metadata={
                "invitation_id": str(inv.id),
                "nume_donator": nume,
                "email_donator": email,
            },
            receipt_email=email or None,
        )
        if config.stripe_account:
            intent_kwargs["transfer_data"] = {"destination": config.stripe_account}

        intent = stripe.PaymentIntent.create(**intent_kwargs)
    except Exception as exc:
        logger.exception("DarDigital PaymentIntent error: %s", exc)
        return JsonResponse({"error": "Eroare la inițierea plății."}, status=500)

    dar = DaruriPrimite.objects.create(
        invitation=inv,
        nume_donator=nume,
        email_donator=email,
        mesaj=mesaj,
        suma=suma,
        moneda=config.moneda,
        status=DaruriPrimite.STATUS_PENDING,
        stripe_payment_intent=intent.id,
        stripe_client_secret=intent.client_secret,
    )

    return JsonResponse({
        "client_secret": intent.client_secret,
        "dar_id": dar.id,
        "publishable_key": _get_publishable_key(),
    })


def _get_publishable_key():
    from django.conf import settings
    return getattr(settings, "STRIPE_PUBLISHABLE_KEY", "")


@csrf_exempt
@require_POST
def dar_digital_webhook(request):
    """Stripe webhook — confirmă plăți dar digital."""
    from django.conf import settings
    stripe = _get_stripe()
    payload = request.body
    sig_header = request.META.get("HTTP_STRIPE_SIGNATURE", "")
    webhook_secret = getattr(settings, "STRIPE_WEBHOOK_SECRET_DAR", None) or settings.STRIPE_WEBHOOK_SECRET

    try:
        event = stripe.Webhook.construct_event(payload, sig_header, webhook_secret)
    except (ValueError, stripe.error.SignatureVerificationError) as exc:
        logger.warning("DarDigital webhook invalid: %s", exc)
        return HttpResponse(status=400)

    if event["type"] == "payment_intent.succeeded":
        pi = event["data"]["object"]
        pi_id = pi.get("id", "")
        try:
            dar = DaruriPrimite.objects.get(stripe_payment_intent=pi_id)
            if dar.status != DaruriPrimite.STATUS_PAID:
                dar.mark_paid()
                _sync_budget(dar)
                _send_dar_receipt(dar)
        except DaruriPrimite.DoesNotExist:
            pass

    elif event["type"] == "payment_intent.payment_failed":
        pi = event["data"]["object"]
        pi_id = pi.get("id", "")
        DaruriPrimite.objects.filter(
            stripe_payment_intent=pi_id,
            status=DaruriPrimite.STATUS_PENDING,
        ).update(status=DaruriPrimite.STATUS_FAILED)

    return HttpResponse(status=200)


def _sync_budget(dar: DaruriPrimite):
    """Adaugă darul în buget ca item la categoria 'Daruri digitale'."""
    if dar.budget_item_created:
        return
    try:
        from core.models import BudgetCategory, BudgetItem
        cat, _ = BudgetCategory.objects.get_or_create(
            invitation=dar.invitation,
            name="Daruri digitale",
            defaults={"order": 999},
        )
        BudgetItem.objects.create(
            category=cat,
            name=f"Dar — {dar.nume_donator}",
            estimated=dar.suma,
            actual=dar.suma,
        )
        dar.budget_item_created = True
        dar.save(update_fields=["budget_item_created"])
    except Exception as exc:
        logger.exception("DarDigital budget sync error: %s", exc)


def _send_dar_receipt(dar: DaruriPrimite):
    if not dar.email_donator:
        return
    try:
        from core.emails import _send
        _send(
            subject=f"Confirmare dar — {dar.invitation.titlu_eveniment or 'eveniment'}",
            template="emails/dar_receipt.html",
            context={
                "dar": dar,
                "invitation": dar.invitation,
            },
            recipient=dar.email_donator,
        )
    except Exception as exc:
        logger.exception("DarDigital receipt email error: %s", exc)
