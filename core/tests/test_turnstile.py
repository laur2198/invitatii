"""Turnstile pe înregistrare, resetare parolă, contact, RSVP și upload de la invitat; B70 (contact).

Cheile oficiale de test Cloudflare: secret 1x…AA trece mereu, 2x…AA pică mereu. Endpoint-ul real nu e
accesibil din toate mediile, deci testele simulează răspunsul documentat al Cloudflare pentru aceste chei;
`TurnstileRetea` îl cheamă pe cel real (în CI, cu TURNSTILE_RETEA=1).
"""
import json
import os
import unittest
from unittest import mock

import requests
from django.contrib.auth.models import User
from django.core import mail
from django.core.checks import run_checks
from django.test import TestCase, override_settings
from django.urls import reverse

from core.models import ContactRequest, GalleryAccessToken, GalleryMedia, Raspunsuri
from core.services import turnstile
from core.services.galerie_acces import _gallery_session_key

from .helpers import PAROLA_TEST, creeaza_invitatie, creeaza_user
from .test_galerie_upload_invitat import png

SITE_TEST = "1x00000000000000000000AA"
SECRET_TRECE = "1x0000000000000000000000000000000AA"
SECRET_PICA = "2x0000000000000000000000000000000AA"
TOKEN = "XXXX.DUMMY.TOKEN.XXXX"


def _cloudflare(url, data=None, timeout=None):
    """Răspunsul documentat al Cloudflare pentru cheile de test."""
    raspuns = mock.Mock()
    raspuns.json.return_value = {"success": data["secret"] == SECRET_TRECE,
                                 "error-codes": [] if data["secret"] == SECRET_TRECE else ["invalid-input-response"]}
    return raspuns


class ServiciuTest(TestCase):
    def setUp(self):
        self.request = self.client.get("/").wsgi_request

    @override_settings(TURNSTILE_SECRET_KEY="")
    def test_fara_chei_dev_sare_verificarea(self):
        self.assertTrue(turnstile.turnstile_valid(self.request, token=""))

    @override_settings(TURNSTILE_SECRET_KEY=SECRET_TRECE, RATELIMIT_IP_META_KEY="HTTP_X_REAL_IP")
    def test_cheie_care_trece_trimite_ip_ul_real(self):
        request = self.client.get("/", HTTP_X_REAL_IP="203.0.113.5").wsgi_request
        with mock.patch("core.services.turnstile.requests.post", side_effect=_cloudflare) as post:
            self.assertTrue(turnstile.turnstile_valid(request, token=TOKEN))
        self.assertEqual(post.call_args.kwargs["data"],
                         {"secret": SECRET_TRECE, "response": TOKEN, "remoteip": "203.0.113.5"})

    @override_settings(TURNSTILE_SECRET_KEY=SECRET_PICA)
    def test_cheie_care_pica_si_token_lipsa(self):
        with mock.patch("core.services.turnstile.requests.post", side_effect=_cloudflare) as post:
            self.assertFalse(turnstile.turnstile_valid(self.request, token=TOKEN))
            self.assertFalse(turnstile.turnstile_valid(self.request, token=""))
        self.assertEqual(post.call_count, 1)  # fără token nu se întreabă Cloudflare

    @override_settings(TURNSTILE_SECRET_KEY=SECRET_TRECE)
    def test_cloudflare_indisponibil_refuza(self):
        with mock.patch("core.services.turnstile.requests.post", side_effect=requests.ConnectionError), \
                self.assertLogs("core.services.turnstile", "WARNING"):
            self.assertFalse(turnstile.turnstile_valid(self.request, token=TOKEN))

    @override_settings(TURNSTILE_SITE_KEY="", TURNSTILE_SECRET_KEY="")
    def test_check_deploy_cere_cheile(self):
        erori = [e.id for e in run_checks(include_deployment_checks=True)]
        self.assertEqual(erori.count("fioriuniti.E001"), 2)


@override_settings(TURNSTILE_SITE_KEY=SITE_TEST, TURNSTILE_SECRET_KEY=SECRET_PICA)
class FluxuriBlocateTest(TestCase):
    """Cu cheia care pică, niciun flux nu salvează nimic."""

    def setUp(self):
        post = mock.patch("core.services.turnstile.requests.post", side_effect=_cloudflare)
        post.start()
        self.addCleanup(post.stop)
        self.owner = creeaza_user("ana")
        self.inv = creeaza_invitatie(self.owner, cu_poze=False)

    def test_inregistrare(self):
        r = self.client.post(reverse("register"), {"username": "nou", "email": "nou@exemplu.ro", "prenume": "N",
                                                   "nume": "N", "password1": PAROLA_TEST, "password2": PAROLA_TEST,
                                                   turnstile.CAMP: TOKEN})
        self.assertEqual(r.status_code, 400)
        self.assertFalse(User.objects.filter(username="nou").exists())

    def test_resetare_parola(self):
        r = self.client.post(reverse("password_reset"), {"email": "ana@exemplu.ro", turnstile.CAMP: TOKEN})
        self.assertEqual(r.status_code, 400)
        self.assertEqual(mail.outbox, [])

    def test_contact(self):
        r = self.client.post(reverse("contact_submit"), json.dumps({"name": "Ion", "email": "ion@exemplu.ro",
                                                                     "message": "Salut", turnstile.CAMP: TOKEN}),
                             content_type="application/json")
        self.assertEqual(r.status_code, 400)
        self.assertFalse(ContactRequest.objects.exists())

    def test_rsvp(self):
        self.client.post(reverse("inv_publica", kwargs={"slug_or_id": self.inv.link_personalizat}),
                         {"raspuns": "da", "prenume": "Ion", "nume": "Pop", turnstile.CAMP: TOKEN})
        self.assertFalse(Raspunsuri.objects.exists())

    def test_upload_invitat(self):
        GalleryAccessToken.objects.create(invitation=self.inv, token="tok", guest_name="Ion", allow_upload=True)
        sesiune = self.client.session
        sesiune[_gallery_session_key(self.inv.id)] = "tok"
        sesiune.save()
        url = reverse("galerie_publica_guest_upload", kwargs={"slug_or_id": self.inv.link_personalizat})
        r = self.client.post(url, {"files": [png()], turnstile.CAMP: TOKEN})
        self.assertEqual(r.status_code, 400)
        self.assertFalse(GalleryMedia.objects.exists())


@override_settings(TURNSTILE_SITE_KEY=SITE_TEST, TURNSTILE_SECRET_KEY=SECRET_TRECE)
class FluxuriPermiseTest(TestCase):
    def setUp(self):
        post = mock.patch("core.services.turnstile.requests.post", side_effect=_cloudflare)
        post.start()
        self.addCleanup(post.stop)
        self.owner = creeaza_user("ana")
        self.inv = creeaza_invitatie(self.owner, cu_poze=False)

    def test_widget_pe_pagini(self):
        for url in (reverse("register"), reverse("password_reset"), reverse("contact"),
                    reverse("inv_publica", kwargs={"slug_or_id": self.inv.link_personalizat})):
            with self.subTest(url=url):
                self.assertContains(self.client.get(url), f'data-sitekey="{SITE_TEST}"')

    def test_rsvp_si_contact_trec_cu_token_valid(self):
        self.client.post(reverse("inv_publica", kwargs={"slug_or_id": self.inv.link_personalizat}),
                         {"raspuns": "da", "prenume": "Ion", "nume": "Pop", turnstile.CAMP: TOKEN})
        self.assertTrue(Raspunsuri.objects.filter(prenume="Ion").exists())
        r = self.client.post(reverse("contact_submit"), json.dumps({
            "name": "Ion", "email": "ion@exemplu.ro", "event": "nunta", "message": "Vrem o invitație",
            turnstile.CAMP: TOKEN}),
            content_type="application/json")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(ContactRequest.objects.exists())


class ContactB70Test(TestCase):
    def test_formularul_trimite_la_endpoint_ul_real(self):
        """B70: JS-ul simula trimiterea (setTimeout) și nu chema serverul."""
        html = self.client.get(reverse("contact")).content.decode()
        self.assertIn(f'fetch("{reverse("contact_submit")}"', html)
        self.assertNotIn("setTimeout(r, 600)", html)


@unittest.skipUnless(os.environ.get("TURNSTILE_RETEA"),
                     "endpoint-ul Cloudflare nu e accesibil aici (CI: TURNSTILE_RETEA=1)")
class TurnstileReteaTest(TestCase):
    """Endpoint-ul real Cloudflare, cu cheile oficiale de test."""

    def test_cheile_de_test_reale(self):
        request = self.client.get("/").wsgi_request
        with override_settings(TURNSTILE_SECRET_KEY=SECRET_TRECE):
            self.assertTrue(turnstile.turnstile_valid(request, token=TOKEN))
        with override_settings(TURNSTILE_SECRET_KEY=SECRET_PICA):
            self.assertFalse(turnstile.turnstile_valid(request, token=TOKEN))
