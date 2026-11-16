"""Servicii de galerie: compresia imaginilor, paginarea (cu fallback pe pozele invitației), token-urile de acces."""
import io
import shutil
import tempfile
from unittest import mock

from django.core.files.base import ContentFile
from django.test import RequestFactory, TestCase, override_settings
from PIL import Image

from core.models import ActivityLog, GalleryAccessToken, GalleryMedia, Raspunsuri
from core.services import galerie, galerie_acces
from core.services.activitate import log_activity

from .helpers import creeaza_invitatie, creeaza_user

MEDIA_TEMP = tempfile.mkdtemp(prefix="fioriuniti-test-servicii-galerie-")


def _imagine(latime, inaltime, mod="RGB", fmt="PNG"):
    buf = io.BytesIO()
    Image.new(mod, (latime, inaltime)).save(buf, format=fmt)
    return ContentFile(buf.getvalue())


@override_settings(MEDIA_ROOT=MEDIA_TEMP)
class CompresieTest(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.addClassCleanup(shutil.rmtree, MEDIA_TEMP, ignore_errors=True)

    def setUp(self):
        self.owner = creeaza_user("ana")
        self.inv = creeaza_invitatie(self.owner, cu_poze=False)

    def _media(self, continut, nume="poza.png", tip=GalleryMedia.TYPE_PHOTO):
        media = GalleryMedia(invitation=self.inv, owner=self.owner, media_type=tip)
        media.file.save(nume, continut, save=False)
        media.save()
        return media

    def test_imagine_mica_primeste_doar_dimensiunile(self):
        media = self._media(_imagine(40, 30))
        galerie._compress_gallery_image(media)
        media.refresh_from_db()
        self.assertEqual((media.width, media.height), (40, 30))
        self.assertTrue(media.file.name.endswith(".png"))

    def test_imagine_mare_e_redusa_la_jpeg(self):
        media = self._media(_imagine(40, 30, mod="RGBA"))
        with mock.patch.object(galerie, "GALLERY_MAX_MP", 300):
            galerie._compress_gallery_image(media)
        media.refresh_from_db()
        self.assertTrue(media.file.name.endswith(".jpg"))
        self.assertLessEqual(media.width * media.height, 300)
        self.assertEqual(media.size, media.file.size)

    def test_video_e_ignorat(self):
        media = self._media(ContentFile(b"x"), nume="clip.mp4", tip=GalleryMedia.TYPE_VIDEO)
        galerie._compress_gallery_image(media)
        media.refresh_from_db()
        self.assertIsNone(media.width)

    def test_fisier_corupt_e_logat_si_nu_ridica(self):
        media = self._media(ContentFile(b"nu e imagine"))
        with self.assertLogs("core.services.galerie", "ERROR"):
            galerie._compress_gallery_image(media)


class PaginareTest(TestCase):
    def setUp(self):
        self.owner = creeaza_user("ana")

    def test_fara_media_foloseste_pozele_invitatiei(self):
        inv = creeaza_invitatie(self.owner)  # toate cele 12 poze ale invitației
        elemente, urmatoare, total, are_media = galerie._get_gallery_media_page(inv, page=1, page_size=5)
        self.assertEqual((len(elemente), urmatoare, total, are_media), (5, True, 12, False))
        self.assertEqual(elemente[0]["id"], "asset-0-imagine_coperta")
        elemente, urmatoare, *_ = galerie._get_gallery_media_page(inv, page=3, page_size=5)
        self.assertEqual((len(elemente), urmatoare, elemente[0]["id"]), (2, False, "asset-10-religioasa_poza_locatie"))

    def test_fara_nimic(self):
        inv = creeaza_invitatie(self.owner, cu_poze=False)
        self.assertEqual(galerie._get_gallery_media_page(inv, page=1), ([], False, 0, False))

    def test_media_in_asteptare_doar_la_cerere(self):
        inv = creeaza_invitatie(self.owner, cu_poze=False)
        GalleryMedia.objects.create(invitation=inv, owner=self.owner, file="g/a.jpg", approved=False,
                                    uploader_name="Ion")
        self.assertEqual(galerie._get_gallery_media_page(inv, page=1)[2], 0)
        elemente, _, total, are_media = galerie._get_gallery_media_page(inv, page=1, include_pending=True)
        self.assertEqual((total, are_media, elemente[0]["status"], elemente[0]["uploaded_by_role"]),
                         (1, True, "pending", "host"))
        self.assertEqual(elemente[0]["uploader_name"], "Ion")


class TokenuriTest(TestCase):
    def setUp(self):
        self.inv = creeaza_invitatie(creeaza_user("ana"), cu_poze=False)

    def _raspuns(self, prenume="Ion", nume="Pop"):
        return Raspunsuri.objects.create(invitatie=self.inv, prenume=prenume, nume=nume, raspuns="da",
                                         confirmare=True, numar_persoane=1)

    def test_token_nou_apoi_reactivat(self):
        raspuns = self._raspuns()
        token = galerie_acces._ensure_gallery_token(self.inv, raspuns)
        self.assertEqual(token.guest_name, "Pop Ion")
        galerie_acces._mark_token_status(self.inv, raspuns, GalleryAccessToken.STATUS_REVOKED)
        token.refresh_from_db()
        self.assertEqual(token.status, GalleryAccessToken.STATUS_REVOKED)
        acelasi = galerie_acces._ensure_gallery_token(self.inv, raspuns, allow_upload=True)
        self.assertEqual((acelasi.pk, acelasi.status, acelasi.allow_upload),
                         (token.pk, GalleryAccessToken.STATUS_ALLOWED, True))

    def test_tokenul_altcuiva_cu_acelasi_nume_nu_e_refolosit(self):
        """B60: identitatea e tokenul, nu numele."""
        strain = GalleryAccessToken.objects.create(invitation=self.inv, token="t1", guest_name="Pop Ion")
        token = galerie_acces._ensure_gallery_token(self.inv, self._raspuns())
        self.assertNotEqual(token.pk, strain.pk)

    def test_tokenul_din_sesiune_e_refolosit(self):
        din_sesiune = GalleryAccessToken.objects.create(invitation=self.inv, token="t1",
                                                        status=GalleryAccessToken.STATUS_RSVP_NO)
        raspuns = self._raspuns()
        self.assertEqual(galerie_acces._ensure_gallery_token(self.inv, raspuns, din_sesiune=din_sesiune).pk,
                         din_sesiune.pk)
        raspuns.refresh_from_db()
        self.assertEqual(raspuns.gallery_access_token_id, din_sesiune.pk)

    def test_tokenul_revocat_din_sesiune_nu_e_reactivat(self):
        revocat = GalleryAccessToken.objects.create(invitation=self.inv, token="t1",
                                                    status=GalleryAccessToken.STATUS_REVOKED)
        token = galerie_acces._ensure_gallery_token(self.inv, self._raspuns(), din_sesiune=revocat)
        self.assertNotEqual(token.pk, revocat.pk)
        revocat.refresh_from_db()
        self.assertEqual(revocat.status, GalleryAccessToken.STATUS_REVOKED)

    def test_marcarea_nu_atinge_tokenul_altcuiva_cu_acelasi_nume(self):
        strain = GalleryAccessToken.objects.create(invitation=self.inv, token="t1", guest_name="Pop Ion",
                                                   allow_upload=True)
        raspuns = self._raspuns()
        self.assertIsNone(galerie_acces._mark_token_status(self.inv, raspuns, GalleryAccessToken.STATUS_RSVP_NO))
        strain.refresh_from_db()
        self.assertEqual((strain.status, strain.allow_upload), (GalleryAccessToken.STATUS_ALLOWED, True))

    def test_link_de_acces(self):
        request = RequestFactory().get("/")
        self.assertEqual(galerie_acces._build_gallery_access_url(request, self.inv, "slug", ""), "")
        self.assertEqual(galerie_acces._build_gallery_access_url(request, self.inv, "slug", "abc"),
                         "http://testserver/galerie-publica/slug/?token=abc")


class JurnalActivitateTest(TestCase):
    def test_fara_invitatie_nu_scrie_nimic(self):
        log_activity(None, None, ActivityLog.ACTION_RSVP_DELETED)
        self.assertFalse(ActivityLog.objects.exists())

    def test_eroarea_de_scriere_e_logata_nu_ridicata(self):
        inv = creeaza_invitatie(creeaza_user("ana"), cu_poze=False)
        with mock.patch.object(ActivityLog.objects, "create", side_effect=RuntimeError), \
                self.assertLogs("core.services.activitate", "ERROR"):
            log_activity(inv, None, ActivityLog.ACTION_RSVP_DELETED)
