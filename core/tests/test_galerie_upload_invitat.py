"""
Upload în galerie de la invitat (galerie_publica_guest_upload_api): token de acces,
validarea tipului și a mărimii, limitele, sanitizarea numelui, notificarea.
"""
import io
import shutil
import tempfile
from unittest import mock

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from core.models import GalleryAccessToken, GalleryMedia, Notificare
from core.services.galerie_acces import _gallery_session_key

from .helpers import creeaza_invitatie, creeaza_user, proceseaza_upload_imediat

MEDIA_TEMP = tempfile.mkdtemp(prefix="fioriuniti-test-upload-")
VIEW = "core.services.galerie_upload"  # constantele de limită sunt citite aici


def png(nume="poza.png"):
    buf = io.BytesIO()
    Image.new("RGB", (40, 30), "#c9d9a0").save(buf, format="PNG")
    return SimpleUploadedFile(nume, buf.getvalue(), content_type="image/png")


@override_settings(MEDIA_ROOT=MEDIA_TEMP)
class UploadInvitatTest(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.addClassCleanup(shutil.rmtree, MEDIA_TEMP, ignore_errors=True)

    def setUp(self):
        proceseaza_upload_imediat(self)
        self.owner = creeaza_user("ana")
        self.inv = creeaza_invitatie(self.owner, cu_poze=False)
        self.url = reverse("galerie_publica_guest_upload", kwargs={"slug_or_id": self.inv.link_personalizat})
        self.token = GalleryAccessToken.objects.create(
            invitation=self.inv, token="tok-ion", guest_name="Ion Pop", allow_upload=True)

    def _cu_token_in_sesiune(self, token="tok-ion"):
        sesiune = self.client.session
        sesiune[_gallery_session_key(self.inv.id)] = token
        sesiune.save()

    def _trimite(self, fisiere, **date):
        return self.client.post(self.url, {"files": fisiere, **date})

    def test_fara_token_sau_fara_drept_de_upload_403(self):
        self.assertEqual(self._trimite([png()]).status_code, 403)
        GalleryAccessToken.objects.filter(pk=self.token.pk).update(allow_upload=False)
        self._cu_token_in_sesiune()
        self.assertEqual(self._trimite([png()]).status_code, 403)
        GalleryAccessToken.objects.filter(pk=self.token.pk).update(
            allow_upload=True, status=GalleryAccessToken.STATUS_REVOKED)
        self.assertEqual(self._trimite([png()]).status_code, 403)
        self.assertFalse(GalleryMedia.objects.exists())

    def test_upload_valid_cu_token_in_sesiune(self):
        self._cu_token_in_sesiune()
        response = self._trimite([png()], uploader_name="<b>Ion</b> Pop", caption="Dans")
        self.assertEqual(response.status_code, 200)
        media = GalleryMedia.objects.get()
        self.assertEqual((media.uploader_name, media.caption, media.media_type, media.approved, media.owner),
                         ("Ion Pop", "Dans", GalleryMedia.TYPE_PHOTO, False, self.owner))
        self.assertEqual(len(response.json()["items"]), 1)
        self.assertTrue(Notificare.objects.filter(user=self.owner, tip=Notificare.TIP_FOTO).exists())

    def test_token_trimis_in_formular_si_auto_aprobare(self):
        type(self.inv).objects.filter(pk=self.inv.pk).update(gallery_auto_approve=True)
        response = self._trimite([png()], token="tok-ion")
        self.assertEqual(response.status_code, 200)
        media = GalleryMedia.objects.get()
        self.assertTrue(media.approved)
        self.assertEqual(media.uploader_name, "Ion Pop")  # numele din token, implicit

    def test_tip_si_marime_invalide(self):
        self._cu_token_in_sesiune()
        text = SimpleUploadedFile("x.html", b"<script>", content_type="text/html")
        with mock.patch(f"{VIEW}.GALLERY_MAX_FILE_SIZE", 10):
            response = self._trimite([png("mare.png"), text])
        self.assertEqual(response.status_code, 400)
        erori = response.json()["errors"]
        self.assertIn("mare.png: fisierul depaseste limita", erori[0])
        self.assertEqual(erori[1], "x.html: format neacceptat (text/html).")
        self.assertFalse(GalleryMedia.objects.exists())

    def test_fisiere_mixte_salveaza_ce_e_valid(self):
        self._cu_token_in_sesiune()
        text = SimpleUploadedFile("x.txt", b"x", content_type="text/plain")
        response = self._trimite([png(), text])
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()["items"]), 1)
        self.assertEqual(len(response.json()["errors"]), 1)

    def test_limite_numar_fisiere_si_galerie_plina(self):
        self._cu_token_in_sesiune()
        with mock.patch(f"{VIEW}.GALLERY_MAX_FILES_PER_REQUEST", 1):
            self.assertEqual(self._trimite([png("a.png"), png("b.png")]).status_code, 400)
        GalleryMedia.objects.create(invitation=self.inv, owner=self.owner, file="g/x.jpg")
        with mock.patch(f"{VIEW}.GALLERY_MAX_MEDIA_PER_INVITATION", 1):
            response = self._trimite([png()])
        self.assertEqual(response.json(), {"error": "Galeria a atins limita maximă de fișiere."})

    def test_fara_fisiere(self):
        self._cu_token_in_sesiune()
        # B55: multipart fără fișiere dădea 500 (RawPostDataException).
        response = self.client.post(self.url, {"uploader_name": "Ion"})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json(), {"error": "Nu ai selectat fisiere."})

    def test_organizatorul_si_invitatia_inexistenta(self):
        self.client.force_login(self.owner)
        self.assertEqual(self._trimite([png()]).status_code, 400)
        url = reverse("galerie_publica_guest_upload", kwargs={"slug_or_id": "nu-exista"})
        self.assertEqual(self.client.post(url, {"files": [png()]}).status_code, 404)


@override_settings(MEDIA_ROOT=MEDIA_TEMP)
class UploadOrganizatorTest(TestCase):
    def setUp(self):
        proceseaza_upload_imediat(self)
        self.owner = creeaza_user("ana")
        self.inv = creeaza_invitatie(self.owner, cu_poze=False)
        self.url = reverse("galerie_publica_upload_api", kwargs={"slug_or_id": self.inv.link_personalizat})

    def test_proprietarul_incarca_strainul_nu(self):
        self.client.force_login(creeaza_user("altul"))
        self.assertEqual(self.client.post(self.url, {"files": [png()]}).status_code, 403)
        self.client.force_login(self.owner)
        self.assertEqual(self.client.post(self.url, {}).status_code, 400)
        response = self.client.post(self.url, {"files": [png()]})
        self.assertEqual(response.status_code, 200)
        media = GalleryMedia.objects.get()
        self.assertEqual((media.owner, media.approved), (self.owner, media._meta.get_field("approved").default))
        url = reverse("galerie_publica_upload_api", kwargs={"slug_or_id": "nu-exista"})
        self.assertEqual(self.client.post(url, {"files": [png()]}).status_code, 404)
