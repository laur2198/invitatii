"""Verificarea emailului (nu blochează contul; obligatorie la plată, la publicare din S7) și conturile sociale
(B20: Google se unește automat cu contul existent la același email verificat, Facebook nu)."""
import re
from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from unittest import mock

from allauth.account.models import EmailAddress
from allauth.core import context as allauth_context
from allauth.socialaccount.adapter import get_adapter
from allauth.socialaccount.helpers import complete_social_login
from allauth.socialaccount.models import SocialAccount, SocialLogin
from django.contrib.auth.models import AnonymousUser, User
from django.contrib.messages.storage.fallback import FallbackStorage
from django.contrib.sessions.backends.db import SessionStore
from django.core import mail
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse

from core.models import Plan, Profile, Purchase
from core.services.verificare_email import email_verificat, poate_publica

from .helpers import PAROLA_TEST, creeaza_invitatie, creeaza_user

SITE = "https://fioriuniti.ro"


def _verifica(user):
    EmailAddress.objects.update_or_create(user=user, email=user.email, defaults={"verified": True, "primary": True})


@override_settings(SITE_URL=SITE)
class VerificareLaInregistrareTest(TestCase):
    def _inregistreaza(self):
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.post(reverse("register"), {
                "email": "maria@exemplu.ro", "password1": PAROLA_TEST, "termeni": "on"})

    def test_linkul_de_confirmare_e_absolut_si_confirma_adresa(self):
        self._inregistreaza()
        user = User.objects.get(email="maria@exemplu.ro")
        self.assertFalse(email_verificat(user))
        confirmare = next(m for m in mail.outbox if "confirm" in m.body.lower())
        link = re.search(rf"{re.escape(SITE)}/social/confirm-email/[^\s]+/", confirmare.body).group(0)
        with self.captureOnCommitCallbacks(execute=True):
            self.client.get(link.removeprefix(SITE))
        self.assertTrue(email_verificat(user))

    def test_contul_neconfirmat_nu_e_blocat(self):
        r = self._inregistreaza()
        self.assertRedirects(r, reverse("onboarding"), fetch_redirect_response=False)  # S4
        r = self.client.post(reverse("onboarding"), {
            "prenume_mireasa": "Maria", "prenume_mire": "Ion", "mod_data": "estimata",
            "luna_estimata": "6", "an_estimat": str(date.today().year + 1)})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 200)


class PlataCereEmailConfirmatTest(TestCase):
    def setUp(self):
        self.user = creeaza_user("ana")
        self.plan = Plan.objects.create(name="Complet", slug="complet-t", price=Decimal("299"))
        self.client.force_login(self.user)

    def test_fara_confirmare_nu_ajunge_la_stripe(self):
        with mock.patch("core.views.plati._get_stripe") as stripe, self.captureOnCommitCallbacks(execute=True):
            r = self.client.post(reverse("stripe_create_checkout"), {"plan_slug": "complet-t"})
        self.assertRedirects(r, reverse("preturi"), fetch_redirect_response=False)
        stripe.assert_not_called()
        self.assertFalse(Purchase.objects.exists())
        self.assertEqual(len(mail.outbox), 1)  # i-am retrimis linkul de confirmare

    def test_cu_confirmare_merge_mai_departe(self):
        _verifica(self.user)
        inv = creeaza_invitatie(self.user, cu_poze=False, pachet=None)
        sesiune = SimpleNamespace(id="cs_1", url="https://checkout.stripe.test/x")
        stripe = SimpleNamespace(checkout=SimpleNamespace(Session=mock.Mock(**{"create.return_value": sesiune})))
        with mock.patch("core.views.plati._get_stripe", return_value=stripe):
            r = self.client.post(reverse("stripe_create_checkout"), {"plan_slug": "complet-t", "inv_id": str(inv.pk)})
        self.assertRedirects(r, "https://checkout.stripe.test/x", fetch_redirect_response=False)


class RetrimiteVerificareTest(TestCase):
    def test_retrimite_si_deja_confirmat(self):
        user = creeaza_user("ana")
        self.client.force_login(user)
        self.assertContains(self.client.get(reverse("cont_setari")), "Trimite din nou linkul de confirmare")
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(reverse("cont_retrimite_verificare"))
        self.assertEqual(len(mail.outbox), 1)
        _verifica(user)
        self.client.post(reverse("cont_retrimite_verificare"))
        self.assertEqual(len(mail.outbox), 1)
        self.assertContains(self.client.get(reverse("cont_setari")), "e confirmată")


class PublicareS7Test(TestCase):
    def test_publicarea_cere_email_confirmat(self):
        user = creeaza_user("ana")
        self.assertFalse(poate_publica(user))
        _verifica(user)
        self.assertTrue(poate_publica(user))

    def test_view_de_publicare_refuza_fara_email_confirmat(self):
        """Pregătit în S2, activ din S7: publicarea cere emailul confirmat."""
        user = creeaza_user("ana")
        inv = creeaza_invitatie(user, cu_poze=False, publicata=False)
        self.client.force_login(user)
        r = self.client.post(reverse("invitatie_publicare", kwargs={"pk": inv.pk}))
        self.assertRedirects(r, reverse("invitatie_hub", kwargs={"pk": inv.pk}), fetch_redirect_response=False)
        inv.refresh_from_db()
        self.assertFalse(inv.e_publicata)
        _verifica(user)
        self.client.post(reverse("invitatie_publicare", kwargs={"pk": inv.pk}))
        inv.refresh_from_db()
        self.assertTrue(inv.e_publicata)


def _furnizori_cu_aplicatie():
    from django.conf import settings
    return {nume: {**conf, "APP": {"client_id": f"test-{nume}", "secret": "s"}}
            for nume, conf in settings.SOCIALACCOUNT_PROVIDERS.items()}


@override_settings(SITE_URL=SITE, SOCIALACCOUNT_PROVIDERS=_furnizori_cu_aplicatie())
class ConturiSocialeTest(TestCase):
    """Fluxul real allauth (complete_social_login), cu datele furnizorului construite local, fără rețea."""

    def _login_social(self, furnizor, email, verificat=None, uid="1"):
        """verificat=None: decide configurația furnizorului (VERIFIED_EMAIL), ca în allauth;
        Google trimite explicit email_verified=True."""
        request = RequestFactory().get("/")
        request.session = SessionStore()
        request.user = AnonymousUser()
        request._messages = FallbackStorage(request)
        cont = SocialAccount(provider=furnizor, uid=uid, extra_data={"email": email})
        provider = get_adapter().get_provider(request, furnizor)
        if verificat is None:
            verificat = furnizor == "google" or get_adapter().is_email_verified(provider, email)
        login = SocialLogin(user=User(email=email, first_name="Ana", last_name="Pop"), account=cont,
                            provider=provider,
                            email_addresses=[EmailAddress(email=email, verified=verificat, primary=True)])
        with allauth_context.request_context(request), self.captureOnCommitCallbacks(execute=True):
            self.raspuns = complete_social_login(request, login)
        return SocialAccount.objects.filter(provider=furnizor, uid=uid).first()

    def test_google_se_uneste_cu_contul_existent(self):
        ana = creeaza_user("ana")
        _verifica(ana)
        cont = self._login_social("google", "ana@exemplu.ro")
        self.assertEqual(cont.user, ana)
        self.assertEqual(User.objects.count(), 1)

    def test_facebook_nu_se_uneste_automat(self):
        """Facebook nu garantează că emailul e verificat → unire automată = risc de preluare a contului."""
        ana = creeaza_user("ana")
        _verifica(ana)
        cont = self._login_social("facebook", "ana@exemplu.ro")
        self.assertTrue(cont is None or cont.user != ana)
        self.assertFalse(SocialAccount.objects.filter(user=ana).exists())

    def test_cont_google_nou_primeste_profil_onboarding_si_bun_venit(self):
        cont = self._login_social("google", "nou@exemplu.ro", uid="42")
        user = cont.user
        profil = Profile.objects.get(user=user)
        self.assertEqual((profil.prenume, profil.nume, profil.onboarding_done), ("Ana", "Pop", False))
        self.assertTrue(email_verificat(user))  # Google: email verificat de furnizor
        self.assertTrue(any("Bun venit" in m.subject for m in mail.outbox))
        # S4: contul social nou ajunge în onboarding; B18: username aleator, nu derivat din nume/email
        self.assertEqual(self.raspuns.url, reverse("onboarding"))
        self.assertRegex(user.username, r"^u_[0-9a-f]{16}$")
