"""Plăți: prețuri, Stripe checkout / success / webhook (Stripe simulat), istoricul plăților, bonul, factura."""
import hashlib
import hmac
import json
import time
from decimal import Decimal
from types import SimpleNamespace
from unittest import mock

import stripe
from allauth.account.models import EmailAddress
from django.contrib.messages import get_messages
from django.test import TestCase, override_settings
from django.urls import reverse

from core.models import Notificare, Plan, Purchase

from .helpers import creeaza_invitatie, creeaza_user

SECRET_WEBHOOK = "whsec_test_fiori"


def _semnatura(payload: str, secret: str = SECRET_WEBHOOK) -> str:
    ts = int(time.time())
    sig = hmac.new(secret.encode(), f"{ts}.{payload}".encode(), hashlib.sha256).hexdigest()
    return f"t={ts},v1={sig}"


def _stripe_simulat(**checkout):
    """`_get_stripe()` simulat: modulul real pentru erori/webhook, `checkout.Session` simulat."""
    sesiuni = mock.Mock(**checkout)
    return SimpleNamespace(checkout=SimpleNamespace(Session=sesiuni), error=stripe.error, Webhook=stripe.Webhook)


class BazaPlati(TestCase):
    def setUp(self):
        self.user = creeaza_user("ana")
        self.plan = Plan.objects.create(name="Complet", slug="complet", price=Decimal("299.00"))
        # S2: plata cere email confirmat (test_verificare_email acoperă cazul neconfirmat).
        EmailAddress.objects.create(user=self.user, email=self.user.email, verified=True, primary=True)
        self.client.force_login(self.user)

    def purchase(self, **campuri):
        return Purchase.objects.create(user=self.user, plan=self.plan, amount=self.plan.price, **campuri)

    def mesaje(self, raspuns):
        return [str(m) for m in get_messages(raspuns.wsgi_request)]


class CheckoutTest(BazaPlati):
    def _checkout(self, stripe_mock, **date):
        with mock.patch("core.views.plati._get_stripe", return_value=stripe_mock):
            return self.client.post(reverse("stripe_create_checkout"), {"plan_slug": "complet", **date})

    def test_plan_inexistent(self):
        r = self.client.post(reverse("stripe_create_checkout"), {"plan_slug": "nu-exista"})
        self.assertRedirects(r, reverse("preturi"), fetch_redirect_response=False)
        self.assertEqual(self.mesaje(r), ["Pachetul selectat nu există."])
        self.assertFalse(Purchase.objects.exists())

    def test_sesiune_creata_cu_pret_inline(self):
        inv = creeaza_invitatie(self.user, cu_poze=False, pachet=None)
        sesiune = SimpleNamespace(id="cs_1", url="https://checkout.stripe.test/x")
        sm = _stripe_simulat(**{"create.return_value": sesiune})
        r = self._checkout(sm, inv_id=str(inv.pk))
        self.assertRedirects(r, "https://checkout.stripe.test/x", fetch_redirect_response=False)
        p = Purchase.objects.get()
        self.assertEqual((p.status, p.stripe_session_id, p.invitation, p.amount),
                         ("pending", "cs_1", inv, Decimal("299")))
        kwargs = sm.checkout.Session.create.call_args.kwargs
        self.assertEqual(kwargs["line_items"][0]["price_data"]["unit_amount"], 29900)
        self.assertEqual(kwargs["metadata"]["purchase_id"], str(p.id))

    def test_price_id_configurat(self):
        Plan.objects.filter(pk=self.plan.pk).update(stripe_price_id="price_123")
        inv = creeaza_invitatie(self.user, cu_poze=False, pachet=None)
        sm = _stripe_simulat(**{"create.return_value": SimpleNamespace(id="cs_2", url="https://x.test/")})
        self._checkout(sm, inv_id=str(inv.pk))
        self.assertEqual(sm.checkout.Session.create.call_args.kwargs["line_items"],
                         [{"price": "price_123", "quantity": 1}])

    def test_b76_fara_invitatie_sau_cu_invitatia_altuia_nu_se_plateste(self):
        strain = creeaza_invitatie(creeaza_user("altul"), slug="alta", cu_poze=False, pachet=None)
        sm = _stripe_simulat()
        for date in ({}, {"inv_id": str(strain.pk)}, {"inv_id": "nu-e-uuid"}):
            with self.subTest(date=date):
                r = self._checkout(sm, **date)
                self.assertRedirects(r, reverse("preturi"), fetch_redirect_response=False)
                self.assertIn("Alegeți invitația pentru care cumpărați pachetul.", self.mesaje(r))
        sm.checkout.Session.create.assert_not_called()
        self.assertFalse(Purchase.objects.exists())

    def test_acelasi_pachet_sau_unul_mai_mic_e_refuzat(self):
        inv = creeaza_invitatie(self.user, cu_poze=False, pachet="premium")
        sm = _stripe_simulat()
        r = self._checkout(sm, inv_id=str(inv.pk))
        self.assertRedirects(r, f"{reverse('preturi')}?inv={inv.pk}", fetch_redirect_response=False)
        self.assertIn("Invitația are deja pachetul Premium.", self.mesaje(r))
        sm.checkout.Session.create.assert_not_called()

    def test_eroare_stripe(self):
        inv = creeaza_invitatie(self.user, cu_poze=False, pachet=None)
        sm = _stripe_simulat(**{"create.side_effect": stripe.error.APIConnectionError("jos")})
        with self.assertLogs("stripe", "ERROR"):
            r = self._checkout(sm, inv_id=str(inv.pk))
        self.assertRedirects(r, reverse("preturi"), fetch_redirect_response=False)
        self.assertEqual(Purchase.objects.get().status, Purchase.STATUS_FAILED)


class PreturiTest(BazaPlati):
    def test_singura_invitatie_e_aleasa_automat(self):
        inv = creeaza_invitatie(self.user, cu_poze=False, pachet=None)
        r = self.client.get(reverse("preturi"))
        self.assertEqual(r.context["invitatie_aleasa"], inv)
        self.assertContains(r, f'name="inv_id" value="{inv.id}"')

    def test_mai_multe_invitatii_alegere_sau_inv_din_url(self):
        a = creeaza_invitatie(self.user, slug="a", cu_poze=False, pachet=None)
        b = creeaza_invitatie(self.user, slug="b", cu_poze=False, pachet=None)
        r = self.client.get(reverse("preturi"))
        self.assertIsNone(r.context["invitatie_aleasa"])
        self.assertContains(r, '<select')
        self.assertContains(r, str(a.id))
        self.assertEqual(self.client.get(reverse("preturi") + f"?inv={b.pk}").context["invitatie_aleasa"], b)
        strain = creeaza_invitatie(creeaza_user("x"), slug="x", cu_poze=False, pachet=None)
        r = self.client.get(reverse("preturi") + f"?inv={strain.pk}")  # a altuia → ignorată
        self.assertIsNone(r.context["invitatie_aleasa"])


class SuccessTest(BazaPlati):
    def _success(self, stripe_mock, session_id="cs_1"):
        with mock.patch("core.views.plati._get_stripe", return_value=stripe_mock):
            return self.client.get(reverse("stripe_success"), {"session_id": session_id})

    def test_platita_marcata_cu_bon(self):
        p = self.purchase(stripe_session_id="cs_1")
        sesiune = SimpleNamespace(payment_status="paid", payment_intent="pi_1")
        sm = _stripe_simulat(**{"retrieve.return_value": sesiune})
        r = self._success(sm)
        self.assertEqual((r.status_code, r.context["plan"]), (200, self.plan))
        p.refresh_from_db()
        self.assertEqual((p.status, p.stripe_payment_intent_id, p.receipt_sent), ("paid", "pi_1", True))
        self.assertEqual(Notificare.objects.filter(user=self.user, tip="plata").count(), 1)

    def test_neplatita_ramane_pending(self):
        p = self.purchase(stripe_session_id="cs_1")
        self._success(_stripe_simulat(**{"retrieve.return_value": SimpleNamespace(payment_status="unpaid")}))
        p.refresh_from_db()
        self.assertEqual(p.status, "pending")

    def test_eroare_stripe_logata(self):
        self.purchase(stripe_session_id="cs_1")
        sm = _stripe_simulat(**{"retrieve.side_effect": stripe.error.APIConnectionError("jos")})
        with self.assertLogs("stripe", "ERROR"):
            self.assertEqual(self._success(sm).status_code, 200)

    def test_sesiunea_altui_user(self):
        Purchase.objects.create(user=creeaza_user("altul"), plan=self.plan, amount=1, stripe_session_id="cs_x")
        r = self._success(_stripe_simulat(), session_id="cs_x")
        self.assertIsNone(r.context["purchase"])

    def test_cancel_si_preturi(self):
        self.assertEqual(self.client.get(reverse("stripe_cancel")).status_code, 200)
        self.assertEqual(list(self.client.get(reverse("preturi")).context["plans"]), [self.plan])


@override_settings(STRIPE_WEBHOOK_SECRET=SECRET_WEBHOOK)
class WebhookTest(BazaPlati):
    def _eveniment(self, purchase_id, tip="checkout.session.completed", payment_status="paid", eveniment_id=None):
        # Stripe dă fiecărui eveniment un id unic; același id de două ori = retrimitere (idempotență).
        self._nr_eveniment = getattr(self, "_nr_eveniment", 0) + 1
        eveniment_id = eveniment_id or f"evt_test_{self._nr_eveniment}"
        return json.dumps({"id": eveniment_id, "object": "event", "type": tip, "data": {"object": {
            "object": "checkout.session", "payment_intent": "pi_9", "payment_status": payment_status,
            "metadata": {"purchase_id": str(purchase_id)}}}})

    def _trimite(self, payload, semnatura=None):
        return self.client.post(reverse("stripe_webhook"), payload, content_type="application/json",
                                HTTP_STRIPE_SIGNATURE=semnatura if semnatura is not None else _semnatura(payload))

    def test_semnatura_invalida(self):
        p = self.purchase()
        with self.assertLogs("stripe", "WARNING"):
            self.assertEqual(self._trimite(self._eveniment(p.id), semnatura="t=1,v1=fals").status_code, 400)
        p.refresh_from_db()
        self.assertEqual(p.status, "pending")

    def test_plata_confirmata_o_singura_data(self):
        p = self.purchase()
        payload = self._eveniment(p.id)
        self.assertEqual(self._trimite(payload).status_code, 200)
        self.assertEqual(self._trimite(payload).status_code, 200)  # Stripe retrimite: idempotent
        p.refresh_from_db()
        self.assertEqual((p.status, p.stripe_payment_intent_id, p.receipt_sent), ("paid", "pi_9", True))
        self.assertEqual(Notificare.objects.filter(user=self.user, tip="plata").count(), 1)

    def test_purchase_inexistent_si_alt_eveniment(self):
        with self.assertLogs("stripe", "ERROR"):
            self.assertEqual(self._trimite(self._eveniment(99999)).status_code, 200)
        p = self.purchase()
        self.assertEqual(self._trimite(self._eveniment(p.id, tip="payment_intent.created")).status_code, 200)
        p.refresh_from_db()
        self.assertEqual(p.status, "pending")

    def test_sesiune_neplatita_si_id_invalid(self):
        """Plată asincronă: `completed` vine cu payment_status=unpaid → nu se marchează."""
        p = self.purchase()
        self.assertEqual(self._trimite(self._eveniment(p.id, payment_status="unpaid")).status_code, 200)
        p.refresh_from_db()
        self.assertEqual(p.status, "pending")
        with self.assertLogs("stripe", "ERROR"):
            self.assertEqual(self._trimite(self._eveniment("abc")).status_code, 200)

    @override_settings(STRIPE_WEBHOOK_SECRET="")
    def test_fara_secret_webhook_refuza_tot(self):
        """B65: cu secretul gol, oricine putea semna un eveniment fals și marca o plată ca achitată."""
        p = self.purchase()
        payload = self._eveniment(p.id)
        with self.assertLogs("stripe", "ERROR"):
            self.assertEqual(self._trimite(payload, semnatura=_semnatura(payload, secret="")).status_code, 400)
        p.refresh_from_db()
        self.assertEqual(p.status, "pending")


class IstoricSiFacturaTest(BazaPlati):
    def test_istoric_doar_ale_mele(self):
        mea = self.purchase()
        Purchase.objects.create(user=creeaza_user("altul"), plan=self.plan, amount=1)
        self.assertEqual(list(self.client.get(reverse("plati")).context["purchases"]), [mea])

    def test_retrimite_bon(self):
        platita = self.purchase(status=Purchase.STATUS_PAID)
        r = self.client.post(reverse("plati_retrimite_bon", args=[platita.id]))
        self.assertRedirects(r, reverse("plati"), fetch_redirect_response=False)
        self.assertEqual(self.mesaje(r), ["Bonul a fost retrimis."])
        self.client.get(reverse("plati"))  # consumă mesajul
        neplatita = self.purchase()
        r = self.client.post(reverse("plati_retrimite_bon", args=[neplatita.id]))
        self.assertEqual(self.mesaje(r), [])

    def test_retrimite_bon_eroare(self):
        p = self.purchase(status=Purchase.STATUS_PAID)
        with mock.patch("core.notificari.notifica_plata_confirmata", side_effect=RuntimeError), \
                self.assertLogs("stripe", "ERROR"):
            r = self.client.post(reverse("plati_retrimite_bon", args=[p.id]))
        self.assertEqual(self.mesaje(r), ["Eroare la trimiterea bonului. Încearcă din nou."])

    def test_factura(self):
        self.assertEqual(self.client.get(reverse("factura_download", args=[self.purchase().id])).status_code, 404)
        p = self.purchase(status=Purchase.STATUS_PAID)
        with self.assertLogs("stripe", "ERROR"):  # xhtml2pdf lipsește (B26) → HTML
            r = self.client.get(reverse("factura_download", args=[p.id]))
        self.assertEqual(r.status_code, 200)
        self.assertIn(f"factura-fioriuniti-{p.id}.html", r["Content-Disposition"])

    def test_plata_altui_user_404(self):
        strain = Purchase.objects.create(user=creeaza_user("altul"), plan=self.plan, amount=1, status="paid")
        self.assertEqual(self.client.post(reverse("plati_retrimite_bon", args=[strain.id])).status_code, 404)
        self.assertEqual(self.client.get(reverse("factura_download", args=[strain.id])).status_code, 404)
