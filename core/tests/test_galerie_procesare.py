"""S8 + B56: procesarea fișierelor din galerie — tipul după conținut, varianta web fără EXIF, originalul păstrat."""
import io

from django.core.files.base import ContentFile
from django.test import TestCase
from PIL import Image

from core.models import GalleryMedia
from core.services import galerie_procesare
from core.services.galerie_procesare import detecteaza_tip

from .helpers import creeaza_invitatie, creeaza_user


def _jpeg_cu_gps(latime=3000, inaltime=2000) -> bytes:
    img = Image.new("RGB", (latime, inaltime), (180, 120, 90))
    exif = Image.Exif()
    exif[0x8825] = {2: (44.0, 26.0, 0.0), 4: (26.0, 6.0, 0.0)}  # GPSInfo: coordonatele telefonului
    exif[0x010F] = "Telefonul lui Ion"
    buf = io.BytesIO()
    img.save(buf, "JPEG", exif=exif)
    return buf.getvalue()


def _heic() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (400, 300), (10, 120, 200)).save(buf, "HEIF")
    return buf.getvalue()


class DetectareTest(TestCase):
    def test_semnaturi(self):
        self.assertEqual(detecteaza_tip(_jpeg_cu_gps(10, 10)[:64]), "photo")
        self.assertEqual(detecteaza_tip(b"\x89PNG\r\n\x1a\n" + b"\0" * 20), "photo")
        self.assertEqual(detecteaza_tip(b"RIFF\0\0\0\0WEBPVP8 "), "photo")
        self.assertEqual(detecteaza_tip(_heic()[:64]), "photo")
        self.assertEqual(detecteaza_tip(b"\0\0\0\x18ftypmp42\0\0\0\0"), "video")
        self.assertEqual(detecteaza_tip(b"\0\0\0\x14ftypqt  \0\0\0\0"), "video")
        for rau in (b"<html><script>", b"<svg xmlns=", b"%PDF-1.7", b"PK\x03\x04", b""):
            with self.subTest(continut=rau):
                self.assertIsNone(detecteaza_tip(rau))


class ProcesareTest(TestCase):
    def setUp(self):
        self.owner = creeaza_user("ana")
        self.inv = creeaza_invitatie(self.owner, cu_poze=False)

    def _media(self, continut, nume="poza.jpg", tip=GalleryMedia.TYPE_PHOTO):
        media = GalleryMedia.toate.create(invitation=self.inv, owner=self.owner, media_type=tip,
                                          stare=GalleryMedia.STARE_PROCESARE, size=len(continut))
        media.file.save(nume, ContentFile(continut), save=True)
        return media

    def test_poza_originalul_ramane_varianta_web_fara_exif(self):
        original = _jpeg_cu_gps()
        media = self._media(original)
        self.assertFalse(GalleryMedia.objects.filter(pk=media.pk).exists())  # în procesare: invizibil
        self.assertEqual(galerie_procesare.proceseaza(media), GalleryMedia.STARE_GATA)
        media.refresh_from_db()
        with media.file.open("rb") as f:
            self.assertEqual(f.read(), original)  # originalul, neatins (înainte era înlocuit cu 2 MP)
        with media.fisier_web.open("rb") as f:
            web = Image.open(io.BytesIO(f.read()))
        self.assertEqual(max(web.size), 2048)
        self.assertNotIn(0x8825, web.getexif())  # fără GPS
        self.assertEqual(len(web.getexif()), 0)
        self.assertEqual((media.width, media.height), (3000, 2000))
        self.assertTrue(GalleryMedia.objects.filter(pk=media.pk).exists())  # gata: vizibil

    def test_heic_de_pe_iphone(self):
        media = self._media(_heic(), nume="IMG_0001.HEIC")
        self.assertEqual(galerie_procesare.proceseaza(media), GalleryMedia.STARE_GATA)
        media.refresh_from_db()
        self.assertTrue(media.fisier_web.name.endswith("-web.jpg"))

    def test_html_declarat_imagine_e_respins_si_sters(self):
        """B56: înainte, tipul se lua din content_type-ul trimis de browser."""
        media = self._media(b"<html><script>alert(1)</script></html>", nume="poza.jpg")
        cale = media.file.name
        storage = media.file.storage
        self.assertEqual(galerie_procesare.proceseaza(media), GalleryMedia.STARE_RESPINS)
        self.assertFalse(storage.exists(cale))
        self.assertFalse(GalleryMedia.objects.filter(pk=media.pk).exists())

    def test_video_declarat_poza_sau_invers_e_respins(self):
        media = self._media(b"\0\0\0\x18ftypmp42" + b"\0" * 40, nume="v.jpg", tip=GalleryMedia.TYPE_PHOTO)
        self.assertEqual(galerie_procesare.proceseaza(media), GalleryMedia.STARE_RESPINS)
        media = self._media(_jpeg_cu_gps(10, 10), nume="p.mp4", tip=GalleryMedia.TYPE_VIDEO)
        self.assertEqual(galerie_procesare.proceseaza(media), GalleryMedia.STARE_RESPINS)

    def test_video_valid_fara_varianta_web(self):
        media = self._media(b"\0\0\0\x18ftypmp42" + b"\0" * 40, nume="v.mp4", tip=GalleryMedia.TYPE_VIDEO)
        self.assertEqual(galerie_procesare.proceseaza(media), GalleryMedia.STARE_GATA)
        media.refresh_from_db()
        self.assertFalse(media.fisier_web)

    def test_imagine_corupta_cu_semnatura_buna_e_respinsa(self):
        media = self._media(b"\xff\xd8\xff\xe0" + b"nu e jpeg" * 10)
        self.assertEqual(galerie_procesare.proceseaza(media), GalleryMedia.STARE_RESPINS)

    def test_galeria_afiseaza_varianta_web_si_descarcarea_originalul(self):
        from core.services.galerie import _serialize_gallery_media
        media = self._media(_jpeg_cu_gps(800, 600))
        galerie_procesare.proceseaza(media)
        media.refresh_from_db()
        date = _serialize_gallery_media(media, self.inv)
        self.assertIn("/web/", date["url_web"])
        self.assertNotIn("/web/", date["url_original_private"])
