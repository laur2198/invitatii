"""
Teste de caracterizare pentru pagina publică a invitației (/inv/<slug>/): fixează
comportamentul ACTUAL înainte ca logica să fie mutată în servicii.
Unele comportamente sunt bug-uri cunoscute (B27, B47) — fixate intenționat, ca
refactorizarea să nu le schimbe pe ascuns; se repară separat.
"""
from datetime import date, timedelta

from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.contrib.messages import get_messages
from django.test import TestCase
from django.urls import reverse

from core.models import Invitatie, InvitatieView, Notificare, Raspunsuri
from core.services.galerie_acces import _gallery_session_key

from .helpers import creeaza_invitatie, creeaza_user

MOBIL = "Mozilla/5.0 (iPhone) Mobile Safari"


class _InvitatiePublica(TestCase):
    def setUp(self):
        self.owner = creeaza_user("ana")
        self.inv = creeaza_invitatie(self.owner, cu_poze=False)
        self.url = reverse("inv_publica", kwargs={"slug_or_id": self.inv.link_personalizat})

    def _mesaje(self, response):
        return [str(m) for m in get_messages(response.wsgi_request)]


class AfisareTest(_InvitatiePublica):
    def test_pagina_si_contextul(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "modele/nunta_minimalist.html")
        ctx = response.context
        self.assertEqual((ctx["obj"], ctx["detalii"]), (self.inv, self.inv))
        self.assertEqual(
            (ctx["is_preview"], ctx["rsvp_closed"], ctx["is_public"], ctx["gallery_access_url"]),
            (False, False, self.inv.is_public, ""),
        )
        self.assertEqual(ctx["site_url"], settings.SITE_URL.rstrip("/"))
        self.assertEqual(response["X-Frame-Options"], "SAMEORIGIN")

    def test_acces_prin_uuid_si_sablon_implicit(self):
        Invitatie.objects.filter(pk=self.inv.pk).update(sablon="")
        response = self.client.get(reverse("inv_publica", kwargs={"slug_or_id": str(self.inv.id)}))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "modele/nunta_minimalist.html")

    def test_inexistenta_stearsa_sau_expirata(self):
        for slug in ("nu-exista", "00000000-0000-0000-0000-000000000000"):
            response = self.client.get(reverse("inv_publica", kwargs={"slug_or_id": slug}))
            self.assertEqual(response.status_code, 404)
            self.assertTemplateUsed(response, "404.html")
        self.inv.soft_delete()
        self.assertEqual(self.client.get(self.url).status_code, 404)
        Invitatie.all_objects.filter(pk=self.inv.pk).update(
            deleted_at=None, expiry_date=date.today() - timedelta(days=1))
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 410)
        self.assertTemplateUsed(response, "utilizator/inv_expirata.html")


class ParolaTest(_InvitatiePublica):
    def setUp(self):
        super().setUp()
        Invitatie.objects.filter(pk=self.inv.pk).update(access_password=make_password("secret"))

    def test_cere_parola_si_respinge_parola_gresita(self):
        self.assertTemplateUsed(self.client.get(self.url), "utilizator/inv_password.html")
        response = self.client.post(self.url, {"_pw_check": "1", "access_password": "gresita"})
        self.assertTemplateUsed(response, "utilizator/inv_password.html")
        self.assertEqual(response.context["error"], "Parolă incorectă.")

    def test_parola_corecta_deblocheaza(self):
        response = self.client.post(self.url, {"_pw_check": "1", "access_password": "secret"})
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "modele/nunta_minimalist.html")
        self.assertTrue(self.client.session[f"inv_access_{self.inv.id}"])
        # B47 (comportament actual): același POST trece și prin RSVP → erori afișate.
        self.assertIn("Alege dacă poți veni.", self._mesaje(response))
        self.assertTemplateUsed(self.client.get(self.url), "modele/nunta_minimalist.html")

    def test_parola_veche_in_clar_e_respinsa(self):
        # B27 (comportament actual): parola stocată în clar nu poate fi folosită.
        Invitatie.objects.filter(pk=self.inv.pk).update(access_password="secret")
        response = self.client.post(self.url, {"_pw_check": "1", "access_password": "secret"})
        self.assertEqual(response.context["error"], "Parolă incorectă.")


class VizualizariTest(_InvitatiePublica):
    def test_vizitator_inregistreaza_vizualizare_si_notifica_o_data(self):
        # B33 (S2): X-Forwarded-For nu mai e crezut (îl poate scrie oricine); hash-ul e HMAC cu sare, din IP-ul real.
        self.client.get(self.url, HTTP_USER_AGENT=MOBIL, HTTP_X_FORWARDED_FOR="1.2.3.4, 10.0.0.1")
        self.client.get(self.url, HTTP_USER_AGENT="Mozilla/5.0 (Windows)")
        vizualizari = list(InvitatieView.objects.filter(invitatie=self.inv).order_by("id"))
        self.assertEqual([v.device for v in vizualizari], ["mobile", "desktop"])
        import hashlib
        self.assertNotEqual(vizualizari[0].ip_hash, hashlib.sha256(b"1.2.3.4").hexdigest())
        self.assertEqual(vizualizari[0].ip_hash, vizualizari[1].ip_hash)  # același client (127.0.0.1)
        self.assertEqual(Notificare.objects.filter(user=self.owner, tip=Notificare.TIP_PRIMA_VIZITA).count(), 1)

    def test_boti_si_proprietarul_nu_sunt_numarati(self):
        self.client.get(self.url, HTTP_USER_AGENT="Googlebot/2.1")
        self.client.force_login(self.owner)
        self.client.get(self.url, HTTP_USER_AGENT=MOBIL)
        self.assertFalse(InvitatieView.objects.exists())


class RsvpPePaginaTest(_InvitatiePublica):
    DATE = {"raspuns": "da", "prenume": "Ion", "nume": "Pop", "numar_persoane": "2"}

    def test_raspuns_valid_salvat_si_acces_galerie(self):
        response = self.client.post(self.url, self.DATE)
        self.assertRedirects(response, self.url, fetch_redirect_response=False)
        self.assertEqual(Raspunsuri.objects.get(invitatie=self.inv).numar_persoane, 2)
        self.assertTrue(self.client.session.get(_gallery_session_key(self.inv.id)))
        self.assertNotEqual(self.client.get(self.url).context["gallery_access_url"], "")

    def test_raspuns_invalid_nu_e_salvat(self):
        response = self.client.post(self.url, {"raspuns": "da", "nume": "Pop"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("Completează prenumele.", self._mesaje(response))
        self.assertFalse(Raspunsuri.objects.exists())

    def test_rsvp_inchis_dupa_termen_sau_dezactivat(self):
        Invitatie.objects.filter(pk=self.inv.pk).update(rsvp_deadline=date.today() - timedelta(days=1))
        self.assertTrue(self.client.get(self.url).context["rsvp_closed"])
        response = self.client.post(self.url, self.DATE)
        self.assertRedirects(response, self.url, fetch_redirect_response=False)
        self.assertIn("Ne pare rău, perioada de confirmare s-a încheiat.", self._mesaje(response))
        Invitatie.objects.filter(pk=self.inv.pk).update(rsvp_deadline=None, rsvp_activ=False)
        self.assertTrue(self.client.get(self.url).context["rsvp_closed"])
        self.assertFalse(Raspunsuri.objects.exists())
