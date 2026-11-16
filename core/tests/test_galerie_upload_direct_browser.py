"""S8, în browser real: poza urcă din Chromium DIRECT în S3 (moto, alt origin → CORS), prin
galerie_upload_direct.js, nu prin serverul Django; apoi apare procesată în galerie."""
import io

from PIL import Image

from core.models import GalleryMedia

from .browser import BrowserTestCase
from .helpers import creeaza_invitatie, creeaza_user, proceseaza_upload_imediat
from .s3_local import S3LocalMixin


class UploadDirectBrowserTest(S3LocalMixin, BrowserTestCase):
    def test_organizatorul_urca_o_poza_direct_in_r2(self):
        proceseaza_upload_imediat(self)
        owner = creeaza_user("ana")
        inv = creeaza_invitatie(owner, slug="galerie-direct", cu_poze=False)
        self._logheaza(owner)
        cereri_s3, cereri_upload_server = [], []
        self.page.on("request", lambda r: cereri_s3.append(r.method) if r.url.startswith(self.s3_endpoint)
                     else (cereri_upload_server.append(r.url) if r.url.endswith("/upload/") else None))
        buf = io.BytesIO()
        Image.new("RGB", (64, 48), "#c9d9a0").save(buf, format="JPEG")

        p = self.page
        p.goto(self._url("galerie_publica", inv.link_personalizat) + "?preview=1")  # organizatorul
        p.click("#uploadBtn")
        p.set_input_files("#fileInput", files=[{"name": "nunta.jpg", "mimeType": "image/jpeg",
                                               "buffer": buf.getvalue()}])
        p.check("#gdpr")
        p.click("#uploadSend")
        p.wait_for_function("() => document.getElementById('uploadModal').getAttribute('aria-hidden') === 'true'")

        self.assertIn("PUT", cereri_s3)          # fișierul a plecat direct spre stocare
        self.assertEqual(cereri_upload_server, [])  # nu prin endpoint-ul vechi de upload
        media = GalleryMedia.toate.get()
        self.assertEqual(media.stare, GalleryMedia.STARE_GATA)
        self.assertTrue(self.exista_in_s3(media.file.name))
        self.assertTrue(self.exista_in_s3(media.fisier_web.name))
