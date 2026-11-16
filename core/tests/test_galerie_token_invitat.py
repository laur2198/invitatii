"""
B60 / B61: accesul la galerie și „pozele mele” sunt legate de tokenul invitatului, nu de numele scris liber.

Doi invitați = două browsere (doi clienți de test, sesiuni separate).
"""
import io
import shutil
import tempfile
import zipfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from PIL import Image

from core.models import GalleryAccessToken, GalleryMedia, Invitatie
from core.services.galerie_acces import _gallery_session_key

from .helpers import creeaza_invitatie, creeaza_user, proceseaza_upload_imediat

MEDIA_TEMP = tempfile.mkdtemp(prefix="fioriuniti-test-token-invitat-")


def _png(nume):
    buf = io.BytesIO()
    Image.new("RGB", (20, 20), "#aabbcc").save(buf, format="PNG")
    return SimpleUploadedFile(nume, buf.getvalue(), content_type="image/png")


class BazaInvitati(TestCase):
    def setUp(self):
        proceseaza_upload_imediat(self)
        self.inv = creeaza_invitatie(creeaza_user("ana"), cu_poze=False)
        self.url_rsvp = reverse("inv_publica", kwargs={"slug_or_id": self.inv.link_personalizat})
        self.ion = Client()      # invitatul real
        self.intrus = Client()   # altcineva, care scrie numele lui Ion în formular

    def rsvp(self, client, raspuns, prenume="Ion", nume="Pop"):
        client.post(self.url_rsvp, {"raspuns": raspuns, "prenume": prenume, "nume": nume})
        return client.session.get(_gallery_session_key(self.inv.id))

    def token(self, valoare):
        return GalleryAccessToken.objects.get(invitation=self.inv, token=valoare)


class AccesGalerieTest(BazaInvitati):
    def test_rsvp_nu_cu_numele_altcuiva_nu_ii_retrage_accesul(self):
        token_ion = self.rsvp(self.ion, "da")
        self.rsvp(self.intrus, "nu")
        self.assertEqual(self.token(token_ion).status, GalleryAccessToken.STATUS_ALLOWED)

    def test_rsvp_da_cu_numele_altcuiva_nu_ii_primeste_tokenul(self):
        token_ion = self.rsvp(self.ion, "da")
        token_intrus = self.rsvp(self.intrus, "da")
        self.assertTrue(token_intrus)
        self.assertNotEqual(token_intrus, token_ion)

    def test_acelasi_invitat_isi_poate_schimba_raspunsul(self):
        token = self.rsvp(self.ion, "da")
        self.rsvp(self.ion, "nu")
        self.assertEqual(self.token(token).status, GalleryAccessToken.STATUS_RSVP_NO)
        self.assertIsNone(self.ion.session.get(_gallery_session_key(self.inv.id)))

    def test_acelasi_browser_reconfirma_fara_token_nou(self):
        token = self.rsvp(self.ion, "da")
        self.assertEqual(self.rsvp(self.ion, "da"), token)
        self.assertEqual(GalleryAccessToken.objects.filter(invitation=self.inv).count(), 1)


@override_settings(MEDIA_ROOT=MEDIA_TEMP)
class PozeleMeleTest(BazaInvitati):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.addClassCleanup(shutil.rmtree, MEDIA_TEMP, ignore_errors=True)

    def setUp(self):
        proceseaza_upload_imediat(self)
        super().setUp()
        Invitatie.objects.filter(pk=self.inv.pk).update(gallery_auto_approve=True)
        self.url_upload = reverse("galerie_publica_guest_upload", kwargs={"slug_or_id": self.inv.link_personalizat})
        self.url_zip = reverse("galerie_download_zip_guest", kwargs={"slug_or_id": self.inv.link_personalizat})

    def _invitat_cu_upload(self, client, prenume):
        token = self.rsvp(client, "da", prenume=prenume)
        GalleryAccessToken.objects.filter(token=token).update(allow_upload=True)
        return token

    def _zip(self, client, token):
        raspuns = client.get(self.url_zip, {"token": token})
        if raspuns.status_code != 200:
            return raspuns.status_code
        return len(zipfile.ZipFile(io.BytesIO(raspuns.content)).namelist())

    def test_zip_contine_doar_fisierele_incarcate_cu_tokenul_meu(self):
        token_ion = self._invitat_cu_upload(self.ion, "Ion")
        token_maria = self._invitat_cu_upload(self.intrus, "Maria")
        self.assertEqual(self.ion.post(self.url_upload, {"files": [_png("ion.png")]}).status_code, 200)
        # Maria încarcă sub numele lui Ion (câmpul e text liber).
        r = self.intrus.post(self.url_upload, {"files": [_png("maria.png")], "uploader_name": "Pop Ion"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self._zip(self.ion, token_ion), 1)
        self.assertEqual(self._zip(self.intrus, token_maria), 1)

    def test_fisierul_retine_tokenul_cu_care_a_fost_incarcat(self):
        token = self._invitat_cu_upload(self.ion, "Ion")
        self.ion.post(self.url_upload, {"files": [_png("ion.png")]})
        self.assertEqual(GalleryMedia.objects.get().access_token.token, token)

    def test_fara_fisiere_proprii_404(self):
        token = self._invitat_cu_upload(self.ion, "Ion")
        self.assertEqual(self._zip(self.ion, token), 404)
