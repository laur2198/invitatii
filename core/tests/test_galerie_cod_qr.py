"""
B92: intrarea în galerie prin codul QR de la nuntă, fără RSVP.

Fiecare invitat = un browser (un client de test, cu sesiunea și cookie-urile lui).
"""
import io
import json
import logging
import shutil
import tempfile
import zipfile
from unittest import mock

from django.contrib.auth.hashers import make_password
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from PIL import Image

from core.models import GalleryAccessToken, GalleryMedia, Invitatie, Raspunsuri
from core.services import galerie_cod
from proiect import ascundere

from .helpers import creeaza_invitatie, creeaza_user, proceseaza_upload_imediat

MEDIA_TEMP = tempfile.mkdtemp(prefix="fioriuniti-test-cod-qr-")


def _png(nume):
    buf = io.BytesIO()
    Image.new("RGB", (20, 20), "#aabbcc").save(buf, format="PNG")
    return SimpleUploadedFile(nume, buf.getvalue(), content_type="image/png")


@override_settings(MEDIA_ROOT=MEDIA_TEMP)
class BazaQR(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.addClassCleanup(shutil.rmtree, MEDIA_TEMP, ignore_errors=True)

    def setUp(self):
        proceseaza_upload_imediat(self)
        self.owner = creeaza_user("ana")
        self.inv = creeaza_invitatie(self.owner, cu_poze=False)
        Invitatie.objects.filter(pk=self.inv.pk).update(gallery_auto_approve=True)
        self.inv.refresh_from_db()
        self.cod = galerie_cod.cod_galerie(self.inv)
        slug = {"slug_or_id": self.inv.link_personalizat}
        self.url = reverse("galerie_publica", kwargs=slug)
        self.url_intra = reverse("galerie_publica_intra", kwargs=slug)
        self.url_acces = reverse("galerie_publica_access_api", kwargs=slug)
        self.url_upload = reverse("galerie_publica_guest_upload", kwargs=slug)
        self.url_zip = reverse("galerie_download_zip_guest", kwargs=slug)
        self.url_media = reverse("galerie_publica_media_api", kwargs=slug)

    def scaneaza(self, client, cod=None):
        return client.get(self.url, {"cod": self.cod if cod is None else cod})

    def intra(self, client, nume="Ion Pop"):
        return client.post(self.url_intra, json.dumps({"nume": nume}), content_type="application/json")

    def acces(self, client):
        return client.post(self.url_acces, json.dumps({}), content_type="application/json").json()

    def invitat_prin_qr(self, nume):
        client = Client()
        self.scaneaza(client)
        self.assertEqual(self.intra(client, nume).status_code, 200)
        return client

    def incarca(self, client, nume_fisier="poza.png"):
        return client.post(self.url_upload, {"files": [_png(nume_fisier)]})


class CodTest(BazaQR):
    def test_codul_are_cel_putin_128_de_biti_si_e_diferit_de_parola(self):
        self.assertGreaterEqual(len(self.cod), 32)  # token_urlsafe(24): 24 de octeți = 192 de biți
        self.assertNotEqual(galerie_cod.genereaza_cod(), galerie_cod.genereaza_cod())
        self.assertEqual(galerie_cod.cod_galerie(self.inv), self.cod)  # stabil până la regenerare

    def test_qr_contine_codul(self):
        self.client.force_login(self.owner)
        with mock.patch("qrcode.QRCode.add_data") as add_data:
            r = self.client.get(reverse("galerie_qr", kwargs={"pk": self.inv.pk}))
        self.assertEqual(r.status_code, 200)
        self.assertTrue(add_data.call_args.args[0].endswith(f"{self.url}?cod={self.cod}"))

    def test_cod_valid_redirectioneaza_fara_cod_in_url(self):
        r = self.scaneaza(self.client)
        self.assertRedirects(r, self.url, fetch_redirect_response=False)
        self.assertNotIn("cod=", r["Location"])

    def test_cod_gresit_refuz_prietenos(self):
        r = self.scaneaza(self.client, cod="gresit")
        self.assertEqual(r.status_code, 403)
        self.assertContains(r, "Codul QR nu mai este valid", status_code=403)
        self.assertEqual(self.intra(self.client).status_code, 403)

    def test_cod_vechi_dupa_regenerare_refuzat(self):
        vechi = self.cod
        galerie_cod.regenereaza(self.inv)
        self.assertEqual(self.scaneaza(self.client, cod=vechi).status_code, 403)

    def test_sesiune_cu_codul_vechi_nu_mai_poate_intra(self):
        self.scaneaza(self.client)
        galerie_cod.regenereaza(self.inv)
        self.assertEqual(self.intra(self.client).status_code, 403)


class IntrareQRTest(BazaQR):
    def test_qr_fara_rsvp_poate_incarca(self):
        self.scaneaza(self.client)
        self.assertEqual(self.acces(self.client)["status"], "NEEDS_NAME")
        self.assertEqual(self.intra(self.client).status_code, 200)
        stare = self.acces(self.client)
        self.assertEqual((stare["status"], stare["can_upload"], stare["has_token"]), ("ALLOWED", True, True))
        self.assertEqual(self.incarca(self.client).status_code, 200)
        media = GalleryMedia.objects.get()
        self.assertEqual(media.access_token.guest_name, "Ion Pop")
        self.assertFalse(Raspunsuri.objects.exists())  # nelegat de RSVP

    def test_tokenul_e_in_cookie_httponly(self):
        r = (self.scaneaza(self.client), self.intra(self.client))[1]
        cookie = r.cookies[galerie_cod.nume_cookie(self.inv)]
        self.assertTrue(cookie["httponly"])
        self.assertEqual(cookie["path"], galerie_cod.COOKIE_CALE)
        token = GalleryAccessToken.objects.get(invitation=self.inv)
        self.assertEqual(cookie.value, token.token)

    def test_fara_nume_refuz(self):
        self.scaneaza(self.client)
        self.assertEqual(self.intra(self.client, nume="  ").status_code, 400)
        self.assertFalse(GalleryAccessToken.objects.exists())

    def test_reincercarea_nu_creeaza_alt_token(self):
        self.scaneaza(self.client)
        self.intra(self.client, "Ion")
        self.intra(self.client, "Ion Pop")
        self.assertEqual(GalleryAccessToken.objects.get().guest_name, "Ion Pop")

    def test_fara_cod_si_fara_token_lipseste_accesul(self):
        self.assertEqual(self.acces(self.client)["status"], "MISSING_TOKEN")
        self.assertEqual(self.incarca(self.client).status_code, 403)

    def test_regenerarea_pastreaza_tokenurile_emise(self):
        ion = self.invitat_prin_qr("Ion")
        galerie_cod.regenereaza(self.inv)
        self.assertEqual(self.incarca(ion).status_code, 200)
        self.assertEqual(self.acces(ion)["status"], "ALLOWED")


class ParolaTest(BazaQR):
    def setUp(self):
        super().setUp()
        Invitatie.objects.filter(pk=self.inv.pk).update(access_password=make_password("secret"))

    def test_fara_cod_galeria_cere_parola_invitatiei(self):
        r = self.client.get(self.url)
        self.assertRedirects(r, reverse("inv_publica", kwargs={"slug_or_id": self.inv.link_personalizat}),
                             fetch_redirect_response=False)

    def test_codul_valid_tine_loc_de_parola_pentru_galerie(self):
        r = self.scaneaza(self.client)
        self.assertEqual(self.client.get(r["Location"]).status_code, 200)
        self.assertEqual(self.client.get(self.url_media).status_code, 200)

    def test_tokenul_de_la_qr_deblocheaza_si_dupa_regenerare(self):
        ion = self.invitat_prin_qr("Ion")
        galerie_cod.regenereaza(self.inv)
        self.assertEqual(ion.get(self.url).status_code, 200)


class PozeleMeleQRTest(BazaQR):
    def _zip(self, client):
        r = client.get(self.url_zip)
        self.assertEqual(r.status_code, 200)
        return zipfile.ZipFile(io.BytesIO(r.content)).namelist()

    def test_izolare_intre_doi_invitati_intrati_prin_qr(self):
        ion = self.invitat_prin_qr("Ion")
        maria = self.invitat_prin_qr("Maria")
        self.assertEqual(self.incarca(ion, "ion.png").status_code, 200)
        self.assertEqual(self.incarca(maria, "maria1.png").status_code, 200)
        self.assertEqual(self.incarca(maria, "maria2.png").status_code, 200)
        self.assertEqual(len(self._zip(ion)), 1)
        self.assertEqual(len(self._zip(maria)), 2)
        ion_media = GalleryMedia.objects.filter(access_token__guest_name="Ion")
        self.assertEqual([m.original_name for m in ion_media], ["ion.png"])

    def test_acelasi_nume_nu_da_acces_la_pozele_altcuiva(self):
        ion = self.invitat_prin_qr("Ion")
        impostor = self.invitat_prin_qr("Ion")
        self.incarca(ion, "ion.png")
        self.assertEqual(impostor.get(self.url_zip).status_code, 404)


class IncarcariOpriteTest(BazaQR):
    def test_oprite_refuza_upload_dar_galeria_ramane_vizibila(self):
        ion = self.invitat_prin_qr("Ion")
        self.client.force_login(self.owner)
        r = self.client.post(reverse("galerie_incarcari", kwargs={"pk": self.inv.pk}), {"oprite": "1"})
        self.assertEqual(r.status_code, 302)
        r = self.incarca(ion)
        self.assertEqual(r.status_code, 403)
        self.assertIn("oprit încărcările", r.json()["error"])
        self.assertFalse(self.acces(ion)["can_upload"])
        self.assertEqual(ion.get(self.url).status_code, 200)
        self.client.post(reverse("galerie_incarcari", kwargs={"pk": self.inv.pk}), {"oprite": "0"})
        self.assertEqual(self.incarca(ion).status_code, 200)

    def test_doar_organizatorul_comuta_si_regenereaza(self):
        self.client.force_login(creeaza_user("strain"))
        for nume in ("galerie_incarcari", "galerie_cod_regenereaza"):
            self.assertEqual(self.client.post(reverse(nume, kwargs={"pk": self.inv.pk}), {"oprite": "1"})
                             .status_code, 404)
        self.inv.refresh_from_db()
        self.assertFalse(self.inv.galerie_incarcari_oprite)
        self.assertEqual(self.inv.galerie_cod, self.cod)

    def test_organizatorul_regenereaza(self):
        self.client.force_login(self.owner)
        r = self.client.post(reverse("galerie_cod_regenereaza", kwargs={"pk": self.inv.pk}))
        self.assertRedirects(r, reverse("galerie_statistici", kwargs={"pk": self.inv.pk}),
                             fetch_redirect_response=False)
        self.inv.refresh_from_db()
        self.assertNotEqual(self.inv.galerie_cod, self.cod)

    def test_pagina_de_statistici_are_butoanele(self):
        self.client.force_login(self.owner)
        r = self.client.get(reverse("galerie_statistici", kwargs={"pk": self.inv.pk}))
        self.assertContains(r, "Oprește încărcările")
        self.assertContains(r, "Regenerează codul QR")


class AscundereTest(SimpleTestCase):
    def test_codul_si_tokenul_sunt_mascate_in_loguri(self):
        logger = logging.getLogger("test.ascundere")
        inregistrare = logger.makeRecord("t", logging.INFO, "f", 1, "GET %s", ("/g/?cod=SECRET&page=2",), None)
        ascundere.AscundeSecrete().filter(inregistrare)
        self.assertEqual(inregistrare.getMessage(), "GET /g/?cod=[ascuns]&page=2")
        self.assertEqual(ascundere.in_text("x?token=abc"), "x?token=[ascuns]")
        self.assertEqual(ascundere.in_text("csrftoken=abc"), "csrftoken=abc")

    def test_codul_e_mascat_in_sentry(self):
        event = {
            "request": {"url": "https://fioriuniti.ro/galerie-publica/a/?cod=SECRET",
                        "query_string": "cod=SECRET&page=2"},
            "logentry": {"message": "Intrare %s", "params": ["cod=SECRET"]},
            "breadcrumbs": {"values": [{"message": "GET /g/?token=T1", "data": {"url": "/g/?cod=SECRET"}}]},
        }
        curat = json.dumps(ascundere.pentru_sentry(event))
        self.assertNotIn("SECRET", curat)
        self.assertNotIn("T1", curat)
        self.assertIn("page=2", curat)

    def test_sentry_foloseste_mascarea(self):
        from proiect import sentry
        with mock.patch("proiect.sentry.sentry_sdk.init") as init:
            sentry.init_sentry("https://k@o.ingest.sentry.io/1", "prod")
        optiuni = init.call_args.kwargs
        self.assertIs(optiuni["before_send"], ascundere.pentru_sentry)
        self.assertIs(optiuni["before_send_transaction"], ascundere.pentru_sentry)

    def test_handlerele_de_log_au_filtrul(self):
        from django.conf import settings
        for nume, handler in settings.LOGGING["handlers"].items():
            self.assertIn("ascunde_secrete", handler.get("filters", []), nume)
