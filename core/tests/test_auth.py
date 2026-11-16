"""
Înregistrare și login, cap-coadă, cu DEBUG=False (cum rulează în producție).
"""
from unittest import mock

from django.contrib.auth import SESSION_KEY
from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from core.models import Profile

from .helpers import PAROLA_TEST, creeaza_user


class InregistrareTest(TestCase):
    def test_pagina_de_inregistrare_se_deschide(self):
        self.assertEqual(self.client.get(reverse("register"), secure=True).status_code, 200)

    def test_inregistrare_cap_coada(self):
        response = self.client.post(reverse("register"), {
            "username": "maria",
            "email": "Maria@Exemplu.ro",
            "nume": "Ionescu",
            "prenume": "Maria",
            "password1": PAROLA_TEST,
            "password2": PAROLA_TEST,
        }, secure=True)

        self.assertRedirects(response, reverse("dashboard"), fetch_redirect_response=False)
        user = User.objects.get(username="maria")
        self.assertEqual(user.email, "maria@exemplu.ro")
        self.assertEqual((user.first_name, user.last_name), ("Maria", "Ionescu"))
        self.assertTrue(Profile.objects.filter(user=user).exists())
        self.assertEqual(int(self.client.session[SESSION_KEY]), user.pk)

        dashboard = self.client.get(reverse("dashboard"), secure=True)
        self.assertEqual(dashboard.status_code, 200)

    def test_email_duplicat_e_respins(self):
        creeaza_user("ana")
        response = self.client.post(reverse("register"), {
            "username": "ana2", "email": "ana@exemplu.ro", "nume": "P", "prenume": "A",
            "password1": PAROLA_TEST, "password2": PAROLA_TEST,
        }, secure=True)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="ana2").exists())


class LoginTest(TestCase):
    def setUp(self):
        cache.clear()  # rate limit-ul de login ține contorul în cache
        self.user = creeaza_user("ana")

    def _login(self, parola=PAROLA_TEST, **extra):
        return self.client.post(
            reverse("login"), {"username": "ana", "password": parola, **extra}, secure=True,
        )

    def test_pagina_de_login_se_deschide(self):
        self.assertEqual(self.client.get(reverse("login"), secure=True).status_code, 200)

    def test_login_cap_coada(self):
        response = self._login()
        self.assertRedirects(response, reverse("dashboard"), fetch_redirect_response=False)
        self.assertEqual(int(self.client.session[SESSION_KEY]), self.user.pk)
        self.assertEqual(self.client.get(reverse("dashboard"), secure=True).status_code, 200)

    def test_login_respecta_next_intern(self):
        response = self._login(next=reverse("budget_summary"))
        self.assertRedirects(response, reverse("budget_summary"), fetch_redirect_response=False)

    def test_login_ignora_next_extern(self):
        response = self._login(next="https://evil.example.com/")
        self.assertRedirects(response, reverse("dashboard"), fetch_redirect_response=False)

    def test_parola_gresita_nu_logheaza(self):
        response = self._login(parola="gresita")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(SESSION_KEY, self.client.session)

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
