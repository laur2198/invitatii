"""
Înregistrare și login, cap-coadă, cu DEBUG=False (cum rulează în producție).

B18: înregistrare doar cu email + parolă + termeni; login doar cu email; username-ul e generat și nu apare.
"""
import re
from unittest import mock

from allauth.account.models import EmailAddress
from django.contrib.auth import SESSION_KEY
from django.contrib.auth.models import User
from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.urls import reverse

from core.forms import ProfileInfoForm
from core.models import Profile

from .helpers import PAROLA_TEST, creeaza_user

DATE_OK = {"email": "Maria@Exemplu.ro", "password1": PAROLA_TEST, "termeni": "on"}


class InregistrareTest(TestCase):
    def _inregistreaza(self, **date):
        return self.client.post(reverse("register"), {**DATE_OK, **date}, secure=True)

    def test_pagina_de_inregistrare_se_deschide(self):
        r = self.client.get(reverse("register"), secure=True)
        self.assertEqual(r.status_code, 200)
        self.assertNotContains(r, 'name="username"')
        self.assertNotContains(r, 'name="password2"')

    def test_inregistrare_cap_coada(self):
        response = self._inregistreaza()

        self.assertEqual(response.status_code, 302)
        user = User.objects.get(email="maria@exemplu.ro")
        self.assertRegex(user.username, r"^u_[0-9a-f]{16}$")  # aleator, fără date personale
        self.assertNotIn("maria", user.username)
        profil = Profile.objects.get(user=user)
        self.assertIsNotNone(profil.termeni_acceptati_la)
        self.assertEqual(int(self.client.session[SESSION_KEY]), user.pk)

    def test_fara_termeni_nu_creeaza_contul(self):
        r = self._inregistreaza(termeni="")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Trebuie să accepți termenii")
        self.assertFalse(User.objects.filter(email="maria@exemplu.ro").exists())

    def test_parola_slaba_sau_ca_emailul_e_respinsa(self):
        for parola in ("12345678", "maria@exemplu.ro"):
            with self.subTest(parola=parola):
                r = self._inregistreaza(password1=parola)
                self.assertEqual(r.status_code, 200)
                self.assertFalse(User.objects.filter(email="maria@exemplu.ro").exists())

    def test_email_duplicat_e_respins_indiferent_de_majuscule(self):
        creeaza_user("maria")  # maria@exemplu.ro
        r = self._inregistreaza(email="MARIA@exemplu.RO")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "deja înregistrată")
        self.assertEqual(User.objects.filter(email__iexact="maria@exemplu.ro").count(), 1)

    def test_baza_de_date_refuza_emailul_duplicat(self):
        """Indexul unic (0055) — pentru cursele care trec de verificarea din formular."""
        creeaza_user("maria")
        with self.assertRaises(IntegrityError), transaction.atomic():
            User.objects.create_user(username="alt", email="MARIA@exemplu.ro", password=PAROLA_TEST)
        # emailurile goale (conturi anonimizate, Facebook fără email) nu se ciocnesc
        User.objects.create_user(username="gol1", email="")
        User.objects.create_user(username="gol2", email="")


class LoginTest(TestCase):
    def setUp(self):
        cache.clear()  # rate limit-ul de login ține contorul în cache
        self.user = creeaza_user("ana")  # ana@exemplu.ro

    def _login(self, parola=PAROLA_TEST, email="ana@exemplu.ro", **extra):
        return self.client.post(
            reverse("login"), {"email": email, "password": parola, **extra}, secure=True,
        )

    def test_pagina_de_login_se_deschide(self):
        r = self.client.get(reverse("login"), secure=True)
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'name="email"')

    def test_login_cap_coada(self):
        response = self._login()
        self.assertRedirects(response, reverse("dashboard"), fetch_redirect_response=False)
        self.assertEqual(int(self.client.session[SESSION_KEY]), self.user.pk)
        self.assertEqual(self.client.get(reverse("dashboard"), secure=True).status_code, 200)

    def test_login_cu_majuscule_in_email(self):
        self.assertEqual(self._login(email="ANA@Exemplu.ro").status_code, 302)

    def test_login_cu_username_nu_mai_merge(self):
        r = self.client.post(reverse("login"), {"email": "ana", "password": PAROLA_TEST}, secure=True)
        self.assertEqual(r.status_code, 200)
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_login_respecta_next_intern(self):
        response = self._login(next=reverse("budget_summary"))
        self.assertRedirects(response, reverse("budget_summary"), fetch_redirect_response=False)

    def test_login_ignora_next_extern(self):
        response = self._login(next="https://evil.example.com/")
        self.assertRedirects(response, reverse("dashboard"), fetch_redirect_response=False)

    def test_parola_gresita_nu_logheaza(self):
        response = self._login(parola="gresita")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "nu sunt corecte")
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_cont_dezactivat_nu_se_logheaza(self):
        self.user.is_active = False
        self.user.save(update_fields=["is_active"])
        self.assertEqual(self._login().status_code, 200)
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_dupa_schimbarea_emailului_adresa_veche_nu_mai_logheaza(self):
        """B79: adresa veche rămânea în EmailAddress (allauth) și permitea în continuare login-ul."""
        EmailAddress.objects.create(user=self.user, email="ana@exemplu.ro", verified=True, primary=True)
        form = ProfileInfoForm(data={"first_name": "Ana", "last_name": "P", "email": "ana.noua@exemplu.ro"},
                               instance=self.user.profile, user=self.user)
        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        self.assertFalse(EmailAddress.objects.filter(user=self.user, email="ana@exemplu.ro").exists())
        self.assertEqual(self._login().status_code, 200)
        self.assertEqual(self._login(email="ana.noua@exemplu.ro").status_code, 302)

    @override_settings(RATELIMIT_ENABLE=True)
    def test_rate_limit_dupa_10_incercari(self):
        # Ceas înghețat: django-ratelimit folosește ferestre fixe de 5 minute; dacă cele 11 cereri treceau
        # peste capătul unei ferestre, contorul se reseta și testul pica la întâmplare.
        with mock.patch("django_ratelimit.core.time.time", return_value=1_800_000_000):
            for _ in range(10):
                self._login(parola="gresita")
            response = self._login()  # a 11-a, chiar cu parola corectă
        self.assertEqual(response.status_code, 429)  # S2: limita răspunde cu 429 Too Many Requests
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_logout(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("logout"), secure=True)
        self.assertRedirects(response, reverse("home"), fetch_redirect_response=False)
        self.assertNotIn(SESSION_KEY, self.client.session)

    def test_adminul_django_se_logheaza_tot_cu_username(self):
        User.objects.create_superuser("staff", "staff@exemplu.ro", PAROLA_TEST)
        r = self.client.post(reverse("admin:login"), {"username": "staff", "password": PAROLA_TEST,
                                                      "next": "/admin/"}, secure=True)
        self.assertEqual(r.status_code, 302)


class UsernameNuApareTest(TestCase):
    """B78: username-ul generat nu se afișează și nu se cere nicăieri."""

    def setUp(self):
        self.user = User.objects.create_user(username="u_0123456789abcdef", email="ana@exemplu.ro",
                                             password=PAROLA_TEST)
        Profile.objects.create(user=self.user, onboarding_done=True)
        self.client.force_login(self.user)

    def test_stergerea_contului_se_confirma_cu_emailul(self):
        pagina = self.client.get(reverse("cont_sterge"), secure=True)
        self.assertContains(pagina, "ana@exemplu.ro")
        self.assertNotContains(pagina, self.user.username)
        # username-ul nu mai e acceptat ca confirmare
        self.client.post(reverse("cont_sterge"), {"confirm_delete": self.user.username}, secure=True)
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, "ana@exemplu.ro")
        self.client.post(reverse("cont_sterge"), {"confirm_delete": "ANA@exemplu.ro"}, secure=True)
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, "")  # anonimizat

    def test_setarile_contului_nu_arata_username_ul(self):
        pagina = self.client.get(reverse("cont_setari"), secure=True)
        self.assertEqual(pagina.status_code, 200)
        self.assertNotContains(pagina, self.user.username)

    def test_numele_afisat_e_numele_complet_sau_emailul(self):
        from core.services.utilizator import nume_afisat
        self.assertEqual(nume_afisat(self.user), "ana@exemplu.ro")
        self.user.first_name, self.user.last_name = "Ana", "Pop"
        self.assertEqual(nume_afisat(self.user), "Ana Pop")
        self.assertEqual(nume_afisat(None), "")


class ContSocialUsernameTest(TestCase):
    def test_adaptorul_genereaza_username_aleator(self):
        from core.adaptoare import AdaptorCont
        user = User(email="ion@gmail.com", first_name="Ion", last_name="Pop")
        AdaptorCont().populate_username(None, user)
        self.assertTrue(re.fullmatch(r"u_[0-9a-f]{16}", user.username))
