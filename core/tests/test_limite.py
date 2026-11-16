"""Rate limit pe IP-ul real (B19, B25, B33): login (IP + cont, global IP), înregistrare, resetare parolă,
contact, RSVP (invitație + IP), ocolirea prin formularele allauth. CGNAT: IP-ul comun nu blochează pe toți."""
import json
import os
import unittest
from unittest import mock

from django.contrib.auth.models import User
from django.core import mail
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from core.models import Raspunsuri
from core.services import limite

from .helpers import PAROLA_TEST, creeaza_invitatie, creeaza_user

IP_A, IP_B = "203.0.113.10", "198.51.100.20"


@override_settings(RATELIMIT_IP_META_KEY="HTTP_X_REAL_IP", RATELIMIT_ENABLE=True)
class BazaLimite(TestCase):
    """Ca în prod: IP-ul vine din X-Real-IP (setat de nginx). Ceas înghețat: ferestre fixe în django-ratelimit."""

    def setUp(self):
        cache.clear()
        ceas = mock.patch("django_ratelimit.core.time.time", return_value=1_800_000_000)
        ceas.start()
        self.addCleanup(ceas.stop)

    def post(self, url, date=None, ip=IP_A, **extra):
        return self.client.post(url, date or {}, HTTP_X_REAL_IP=ip, **extra)


class IpClientTest(BazaLimite):
    def test_ip_din_antetul_nginx_nu_din_x_forwarded_for(self):
        request = self.client.get("/", HTTP_X_REAL_IP=IP_A, HTTP_X_FORWARDED_FOR="1.2.3.4").wsgi_request
        self.assertEqual(limite.ip_client(request), IP_A)

    @override_settings(RATELIMIT_IP_META_KEY=None)
    def test_dev_foloseste_remote_addr(self):
        request = self.client.get("/", HTTP_X_REAL_IP=IP_A).wsgi_request
        self.assertEqual(limite.ip_client(request), "127.0.0.1")

    def test_hash_ip_cu_sare_nu_sha256_simplu(self):
        """B33: un SHA-256 fără sare al unui IPv4 se inversează prin forță brută."""
        import hashlib
        request = self.client.get("/", HTTP_X_REAL_IP=IP_A).wsgi_request
        self.assertNotEqual(limite.hash_ip(request), hashlib.sha256(IP_A.encode()).hexdigest())
        self.assertNotEqual(limite.hash_ip(request, sare="inv-1"), limite.hash_ip(request, sare="inv-2"))
        self.assertEqual(limite.hash_ip(request, sare="inv-1"), limite.hash_ip(request, sare="inv-1"))


class LoginTest(BazaLimite):
    def setUp(self):
        super().setUp()
        self.url = reverse("login")
        creeaza_user("ana")

    def test_pe_cont_si_ip(self):
        for _ in range(10):
            self.post(self.url, {"username": "ana", "password": "gresita"})
        r = self.post(self.url, {"username": "ana", "password": PAROLA_TEST})
        self.assertEqual(r.status_code, 429)
        # CGNAT: alt user de pe același IP nu e blocat; același user de pe alt IP nici el.
        creeaza_user("ion")
        self.assertEqual(self.post(self.url, {"username": "ion", "password": PAROLA_TEST}).status_code, 302)
        self.client.logout()
        r = self.post(self.url, {"username": "ana", "password": PAROLA_TEST}, ip=IP_B)
        self.assertEqual(r.status_code, 302)

    def test_limita_globala_pe_ip(self):
        for i in range(100):
            self.post(self.url, {"username": f"u{i}", "password": "x"})
        self.assertEqual(self.post(self.url, {"username": "ana", "password": PAROLA_TEST}).status_code, 429)
        self.assertEqual(self.post(self.url, {"username": "ana", "password": PAROLA_TEST}, ip=IP_B).status_code,
                         302)


class InregistrareTest(BazaLimite):
    def test_5_pe_ora_pe_ip(self):
        url = reverse("register")
        for i in range(5):
            self.post(url, {"username": f"x{i}"})  # formular invalid: tot contează
        r = self.post(url, {"username": "nou", "email": "nou@exemplu.ro", "first_name": "N", "last_name": "N",
                            "password1": PAROLA_TEST, "password2": PAROLA_TEST})
        self.assertEqual(r.status_code, 429)
        self.assertFalse(User.objects.filter(username="nou").exists())


class ResetareParolaTest(BazaLimite):
    def setUp(self):
        super().setUp()
        self.url = reverse("password_reset")
        creeaza_user("ana")

    def test_3_pe_ora_pe_email_chiar_de_pe_ip_diferite(self):
        for i in range(3):
            self.assertEqual(self.post(self.url, {"email": "ana@exemplu.ro"}, ip=f"192.0.2.{i}").status_code, 302)
        r = self.post(self.url, {"email": "ANA@exemplu.ro"}, ip="192.0.2.99")
        self.assertEqual(r.status_code, 429)
        self.assertEqual(len(mail.outbox), 3)

    def test_5_pe_ora_pe_ip(self):
        for i in range(5):
            self.post(self.url, {"email": f"x{i}@exemplu.ro"})
        self.assertEqual(self.post(self.url, {"email": "ana@exemplu.ro"}).status_code, 429)
        self.assertEqual(len(mail.outbox), 0)


class ContactTest(BazaLimite):
    def test_5_pe_ora_pe_ip(self):
        url = reverse("contact_submit")
        date = json.dumps({"name": "Ion", "email": "ion@exemplu.ro", "message": "Salut"})
        for _ in range(5):
            self.client.post(url, date, content_type="application/json", HTTP_X_REAL_IP=IP_A)
        r = self.client.post(url, date, content_type="application/json", HTTP_X_REAL_IP=IP_A)
        self.assertEqual(r.status_code, 429)
        self.assertEqual(self.client.post(url, date, content_type="application/json",
                                          HTTP_X_REAL_IP=IP_B).status_code != 429, True)


class RsvpTest(BazaLimite):
    def setUp(self):
        super().setUp()
        owner = creeaza_user("ana")
        self.inv = creeaza_invitatie(owner, cu_poze=False)
        self.alta = creeaza_invitatie(owner, slug="alta", cu_poze=False)

    def _rsvp(self, inv, ip=IP_A, prenume="Ion"):
        url = reverse("inv_publica", kwargs={"slug_or_id": inv.link_personalizat})
        return self.post(url, {"raspuns": "da", "prenume": prenume, "nume": "Pop"}, ip=ip)

    def test_30_pe_ora_pe_invitatie_si_ip(self):
        for i in range(30):
            self._rsvp(self.inv, prenume=f"P{i}")  # o familie întreagă pe același Wi-Fi: trec toate
        self.assertEqual(Raspunsuri.objects.filter(invitatie=self.inv).count(), 30)
        self._rsvp(self.inv, prenume="Al31lea")
        self.assertFalse(Raspunsuri.objects.filter(prenume="Al31lea").exists())
        self._rsvp(self.inv, ip=IP_B, prenume="AltIp")
        self._rsvp(self.alta, prenume="AltaInvitatie")
        self.assertTrue(Raspunsuri.objects.filter(prenume="AltIp").exists())
        self.assertTrue(Raspunsuri.objects.filter(prenume="AltaInvitatie").exists())


class OcolireAllauthTest(TestCase):
    def test_formularele_allauth_trimit_la_view_urile_proprii(self):
        for ruta_allauth, ruta_proprie in (("/social/login/", "login"), ("/social/signup/", "register"),
                                           ("/social/password/reset/", "password_reset")):
            with self.subTest(ruta=ruta_allauth):
                r = self.client.post(ruta_allauth + "?next=/dashboard/", {"login": "x", "password": "y"})
                self.assertIn(r.status_code, (301, 302))
                self.assertEqual(r["Location"], reverse(ruta_proprie) + "?next=/dashboard/")


@unittest.skipUnless(os.environ.get("REDIS_URL"), "fără REDIS_URL (CI are serviciu Redis)")
class RedisComunTest(BazaLimite):
    """B25: contorul e comun tuturor worker-ilor — două conexiuni separate la Redis văd același număr."""

    def test_contor_comun_in_redis(self):
        redis = {"BACKEND": "django.core.cache.backends.redis.RedisCache", "LOCATION": os.environ["REDIS_URL"],
                 "KEY_PREFIX": "test-limite"}
        with override_settings(CACHES={"default": redis}):
            from django.core.cache import caches
            caches["default"].clear()
            url = reverse("contact_submit")
            for _ in range(5):
                self.client.post(url, "{}", content_type="application/json", HTTP_X_REAL_IP=IP_A)
            caches["default"].close()  # „alt worker”: conexiune nouă
            r = self.client.post(url, "{}", content_type="application/json", HTTP_X_REAL_IP=IP_A)
            self.assertEqual(r.status_code, 429)
            caches["default"].clear()
