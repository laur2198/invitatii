"""S7: upgrade cu diferența (credit = tot ce s-a plătit), add-on Galerie doar pe Esențial, webhook idempotent."""
import json
from decimal import Decimal
from types import SimpleNamespace
from unittest import mock

from allauth.account.models import EmailAddress
from django.test import TestCase, override_settings
from django.urls import reverse

from core.models import EvenimentStripe, Notificare, Plan, Purchase
from core.services import oferte, pachete

from .helpers import creeaza_invitatie, creeaza_user, cumpara_pachet, plan_test
from .test_plati import SECRET_WEBHOOK, _semnatura, _stripe_simulat


class BazaOferte(TestCase):
    def setUp(self):
        self.user = creeaza_user("ana")
        EmailAddress.objects.create(user=self.user, email=self.user.email, verified=True, primary=True)
        for slug in ("esential", "complet", "premium", "galerie"):
            plan_test(slug)

    def inv(self, *pachete_platite, slug="inv"):
        inv = creeaza_invitatie(self.user, slug=slug, cu_poze=False, pachet=None)
        for p in pachete_platite:
            cumpara_pachet(inv, p)
        return inv

    def plan(self, slug):
        return Plan.objects.get(slug=slug)


class OferteTest(BazaOferte):
    def test_primul_pachet_pret_intreg(self):
        o = oferte.oferta(self.inv(), self.plan("esential"))
        self.assertEqual((o.tip, o.pret, o.eticheta),
                         (Purchase.TIP_PACHET, Decimal("179"), "Cumpără Esențial — 179 lei"))

    def test_upgrade_scade_tot_ce_s_a_platit(self):
        self.assertEqual(oferte.oferta(self.inv("esential"), self.plan("premium")).pret, Decimal("270"))
        o = oferte.oferta(self.inv("esential", "galerie", slug="b"), self.plan("premium"))
        self.assertEqual((o.tip, o.pret), (Purchase.TIP_UPGRADE, Decimal("71")))  # 449 − 179 − 199
        o = oferte.oferta(self.inv("complet", slug="c"), self.plan("premium"))
        self.assertEqual(o.eticheta, "Upgrade la Premium — 150 lei, include galeria")

    def test_upgrade_gratuit_cand_s_a_platit_destul(self):
        # Complet + Galerie cumpărate înainte de regula nouă: 498 ≥ 449
        o = oferte.oferta(self.inv("complet", "galerie"), self.plan("premium"))
        self.assertTrue(o.gratuita)
        self.assertEqual(o.pret, Decimal("0"))
        self.assertIn("gratuit", o.eticheta)

    def test_acelasi_pachet_sau_unul_mai_mic_e_refuzat(self):
        inv = self.inv("complet")
        for slug in ("esential", "complet"):
            with self.subTest(slug=slug), self.assertRaisesMessage(oferte.Refuz, "are deja pachetul Complet"):
                oferte.oferta(inv, self.plan(slug))

    def test_add_on_galerie_doar_pe_esential(self):
        self.assertEqual(oferte.oferta(self.inv("esential"), self.plan("galerie")).pret, Decimal("199"))
        with self.assertRaisesMessage(oferte.Refuz, "Upgrade la Premium — 150 lei, include galeria"):
            oferte.oferta(self.inv("complet", slug="c"), self.plan("galerie"))
        with self.assertRaisesMessage(oferte.Refuz, "Esențial"):
            oferte.oferta(self.inv(slug="g"), self.plan("galerie"))
        with self.assertRaisesMessage(oferte.Refuz, "are deja galeria"):
            oferte.oferta(self.inv("premium", slug="p"), self.plan("galerie"))

    def test_oferta_galerie_dupa_pachet(self):
        self.assertEqual(oferte.oferta_galerie(self.inv("esential")).tip, Purchase.TIP_ADDON)
        complet = oferte.oferta_galerie(self.inv("complet", slug="c"))
        self.assertEqual((complet.plan.slug, complet.pret), ("premium", Decimal("150")))
        self.assertEqual(oferte.oferta_galerie(self.inv(slug="g")).plan.slug, "premium")
        self.assertIsNone(oferte.oferta_galerie(self.inv("premium", slug="p")))

    def test_platile_neconfirmate_nu_intra_in_credit(self):
        inv = self.inv("esential")
        Purchase.objects.create(user=self.user, plan=self.plan("complet"), invitation=inv, amount=Decimal("120"),
                                status=Purchase.STATUS_PENDING)
        self.assertEqual(oferte.total_platit(inv), Decimal("179"))


class CheckoutTest(BazaOferte):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.user)

    def _checkout(self, plan_slug, inv, sm=None):
        sm = sm or _stripe_simulat(**{"create.return_value": SimpleNamespace(id="cs_x", url="https://stripe.test/x")})
        with mock.patch("core.views.plati._get_stripe", return_value=sm):
            r = self.client.post(reverse("stripe_create_checkout"), {"plan_slug": plan_slug, "inv_id": str(inv.pk)})
        return r, sm

    def test_upgrade_plateste_diferenta(self):
        inv = self.inv("esential")
        r, sm = self._checkout("premium", inv)
        self.assertEqual(r.status_code, 302)
        p = Purchase.objects.get(invitation=inv, status=Purchase.STATUS_PENDING)
        self.assertEqual((p.tip, p.amount, p.plan.slug), (Purchase.TIP_UPGRADE, Decimal("270"), "premium"))
        linie = sm.checkout.Session.create.call_args.kwargs["line_items"][0]["price_data"]
        self.assertEqual(linie["unit_amount"], 27000)
        self.assertIn("Upgrade la Premium", linie["product_data"]["name"])
        self.assertEqual(sm.checkout.Session.create.call_args.kwargs["metadata"]["tip"], "upgrade")

    def test_upgrade_gratuit_fara_stripe(self):
        inv = self.inv("complet", "galerie")
        r, sm = self._checkout("premium", inv)
        self.assertRedirects(r, reverse("invitatie_hub", kwargs={"pk": inv.pk}), fetch_redirect_response=False)
        sm.checkout.Session.create.assert_not_called()
        self.assertEqual(pachete.drepturi(inv).pachet, "premium")
        self.assertEqual(Purchase.objects.get(invitation=inv, plan__slug="premium").amount, Decimal("0"))

    def test_add_on_pe_esential_si_refuz_pe_complet(self):
        esential = self.inv("esential")
        self._checkout("galerie", esential)
        self.assertEqual(Purchase.objects.get(invitation=esential, tip=Purchase.TIP_ADDON).amount, Decimal("199"))
        complet = self.inv("complet", slug="c")
        r, sm = self._checkout("galerie", complet)
        sm.checkout.Session.create.assert_not_called()
        mesaje = [str(m) for m in r.wsgi_request._messages]
        self.assertTrue(any("Upgrade la Premium — 150 lei, include galeria" in m for m in mesaje))
        self.assertFalse(Purchase.objects.filter(invitation=complet, tip=Purchase.TIP_ADDON).exists())


class PaginiTest(BazaOferte):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.user)

    def test_preturi_complet_ofera_upgrade_in_loc_de_add_on(self):
        inv = self.inv("complet")
        r = self.client.get(reverse("preturi") + f"?inv={inv.pk}")
        self.assertContains(r, "Upgrade la Premium — 150 lei, include galeria")
        self.assertNotContains(r, "Adaugă galeria")

    def test_preturi_esential_ofera_add_on(self):
        r = self.client.get(reverse("preturi") + f"?inv={self.inv('esential').pk}")
        self.assertContains(r, "Adaugă galeria — 199 lei")
        self.assertContains(r, "Upgrade la Premium — 270 lei")

    def test_pagina_402_a_galeriei(self):
        for pachet, text in (("esential", "Adaugă galeria — 199 lei"),
                             ("complet", "Upgrade la Premium — 150 lei, include galeria")):
            inv = self.inv(pachet, slug=pachet)
            with self.subTest(pachet=pachet):
                r = self.client.get(reverse("galerie_foto") + f"?inv={inv.pk}")
                self.assertContains(r, text, status_code=402)
                r = self.client.get(reverse("galerie_qr", kwargs={"pk": inv.pk}), HTTP_ACCEPT="application/json")
                self.assertEqual(r.json()["oferta"], text)


@override_settings(STRIPE_WEBHOOK_SECRET=SECRET_WEBHOOK)
class WebhookIdempotentTest(BazaOferte):
    def _eveniment(self, purchase, eveniment_id="evt_dublu", tip="checkout.session.completed"):
        return json.dumps({"id": eveniment_id, "object": "event", "type": tip, "data": {"object": {
            "object": "checkout.session", "payment_intent": "pi_1", "payment_status": "paid",
            "metadata": {"purchase_id": str(purchase.pk)}}}})

    def _trimite(self, payload):
        return self.client.post(reverse("stripe_webhook"), payload, content_type="application/json",
                                HTTP_STRIPE_SIGNATURE=_semnatura(payload))

    def _plata(self):
        return Purchase.objects.create(user=self.user, plan=self.plan("esential"), invitation=self.inv(),
                                       amount=Decimal("179"))

    def test_acelasi_eveniment_de_doua_ori_o_singura_plata(self):
        p = self._plata()
        payload = self._eveniment(p)
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(self._trimite(payload).status_code, 200)
            self.assertEqual(self._trimite(payload).status_code, 200)
        p.refresh_from_db()
        self.assertEqual(p.status, Purchase.STATUS_PAID)
        self.assertEqual(EvenimentStripe.objects.count(), 1)
        self.assertEqual(Notificare.objects.filter(user=self.user, tip="plata").count(), 1)

    def test_procesarea_esuata_nu_marcheaza_evenimentul(self):
        p = self._plata()
        payload = self._eveniment(p)
        with mock.patch("core.services.plati.confirma_plata", side_effect=RuntimeError("DB căzut")), \
                self.assertRaises(RuntimeError):
            self._trimite(payload)
        self.assertFalse(EvenimentStripe.objects.exists())  # Stripe poate retrimite
        self._trimite(payload)
        p.refresh_from_db()
        self.assertEqual(p.status, Purchase.STATUS_PAID)

    def test_sesiunea_expirata_marcheaza_plata_esuata(self):
        p = self._plata()
        self._trimite(self._eveniment(p, eveniment_id="evt_exp", tip="checkout.session.expired"))
        p.refresh_from_db()
        self.assertEqual(p.status, Purchase.STATUS_FAILED)
