"""S8: upload direct din browser în R2 — inițiere (drepturi, tip, mărime, cotă), PUT semnat / multipart,
confirmare (mărimea reală din stocare), validarea după conținut pe S3 (B56), anulare, curățenia zilnică.
S3 = moto (core/tests/s3_local.py)."""
import io
import json
from datetime import timedelta
from unittest import mock

import requests
from django.conf import settings
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from core.models import GalleryAccessToken, GalleryMedia, Invitatie, Notificare
from core.services import galerie_cod, galerie_direct, pachete

from .helpers import creeaza_invitatie, creeaza_user, proceseaza_upload_imediat
from .s3_local import S3LocalMixin

MB = 1024 * 1024


def png() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (40, 30), "#c9d9a0").save(buf, format="PNG")
    return buf.getvalue()


def mp4(marime) -> bytes:
    cap = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom"
    return cap + b"\x00" * (marime - len(cap))


class Baza(S3LocalMixin, TestCase):
    def setUp(self):
        super().setUp()
        proceseaza_upload_imediat(self)
        self.owner = creeaza_user("ana")
        self.inv = creeaza_invitatie(self.owner, cu_poze=False)  # Premium: are galerie
        self.token = GalleryAccessToken.objects.create(
            invitation=self.inv, token="tok-ion", guest_name="Ion Pop", allow_upload=True)

    def post(self, nume, corp, client=None, inv=None):
        url = reverse(nume, kwargs={"slug_or_id": (inv or self.inv).link_personalizat})
        return (client or self.client).post(url, json.dumps(corp), content_type="application/json")

    def init(self, *fisiere, token="tok-ion", **extra):
        meta = [{"name": n, "type": t, "size": len(c) if isinstance(c, bytes) else c} for n, t, c in fisiere]
        return self.post("galerie_upload_direct_init", {"token": token, "files": meta, **extra})

    def confirma(self, *items, token="tok-ion", client=None):
        return self.post("galerie_upload_direct_confirma", {"token": token, "items": list(items)}, client=client)

    def urca(self, instr, continut):
        r = requests.put(instr["url"], data=continut, headers=instr["headers"], timeout=10)
        self.assertEqual(r.status_code, 200)


class FluxTest(Baza):
    def test_poza_de_la_invitat_cap_coada(self):
        r = self.init(("nunta.png", "image/png", png()), uploader_name="Ion <b>Pop</b>")
        self.assertEqual(r.status_code, 200, r.content)
        instr = r.json()["items"][0]
        self.assertEqual((instr["metoda"], instr["index"]), ("put", 0))
        media = GalleryMedia.toate.get(pk=instr["id"])
        self.assertEqual(media.stare, GalleryMedia.STARE_INCARCARE)
        self.assertTrue(media.file.name.startswith(f"gallery/{self.inv.pk}/"))
        self.assertFalse(GalleryMedia.objects.exists())  # neconfirmat → invizibil

        self.urca(instr, png())
        r = self.confirma({"id": instr["id"]})
        self.assertEqual(r.status_code, 200, r.content)
        media.refresh_from_db()
        self.assertEqual((media.stare, media.uploader_name, media.access_token), (GalleryMedia.STARE_GATA,
                                                                                  "Ion Pop", self.token))
        self.assertTrue(self.exista_in_s3(media.fisier_web.name))  # varianta web, tot în bucket-ul privat
        self.assertEqual(Notificare.objects.filter(user=self.owner, tip="foto_noua").count(), 1)

    def test_video_mare_pe_parti(self):
        with mock.patch.object(galerie_direct, "PRAG_MULTIPART", MB), mock.patch.object(galerie_direct, "PARTE",
                                                                                         5 * MB):
            continut = mp4(5 * MB + 100)
            instr = self.init(("dans.mp4", "video/mp4", continut)).json()["items"][0]
            self.assertEqual((instr["metoda"], len(instr["urls"])), ("multipart", 2))
            parti = []
            for n, url in enumerate(instr["urls"], start=1):
                bucata = continut[(n - 1) * 5 * MB:n * 5 * MB]
                parti.append({"PartNumber": n, "ETag": requests.put(url, data=bucata, timeout=10).headers["ETag"]})
            r = self.confirma({"id": instr["id"], "parts": parti})
        self.assertEqual(r.status_code, 200, r.content)
        media = GalleryMedia.toate.get(pk=instr["id"])
        self.assertEqual((media.stare, media.media_type, media.upload_id), (GalleryMedia.STARE_GATA, "video", ""))
        self.assertEqual(self.s3.head_object(Bucket="fiori-test-privat", Key=media.file.name)["ContentLength"],
                         len(continut))

    def test_procesarea_citeste_doar_capul_fisierului_din_r2(self):
        continut = mp4(3 * MB)
        instr = self.init(("v.mp4", "video/mp4", continut)).json()["items"][0]
        self.urca(instr, continut)
        with mock.patch("storages.backends.s3.S3File.read", side_effect=AssertionError("descărcare întreagă")):
            self.assertEqual(self.confirma({"id": instr["id"]}).status_code, 200)
        self.assertEqual(GalleryMedia.toate.get(pk=instr["id"]).stare, GalleryMedia.STARE_GATA)

    def test_organizatorul_incarca_fara_token_si_fara_limita_de_numar(self):
        self.client.force_login(self.owner)
        with mock.patch.object(galerie_direct, "GALLERY_MAX_MEDIA_PER_INVITATION", 0):
            instr = self.init(("a.png", "image/png", png()), token="").json()["items"][0]
        self.urca(instr, png())
        self.assertEqual(self.confirma({"id": instr["id"]}, token="").status_code, 200)
        media = GalleryMedia.objects.get()
        self.assertEqual((media.owner, media.access_token), (self.owner, None))

    def test_pagina_galeriei_activeaza_uploadul_direct_doar_pe_r2(self):
        url = reverse("galerie_publica", kwargs={"slug_or_id": self.inv.link_personalizat})
        self.assertContains(self.client.get(url), 'data-upload-direct-endpoint="/galerie-publica/')
        with override_settings(STORAGES={**settings.STORAGES, "privat": settings.STORAGES["default"]}):
            self.assertContains(self.client.get(url), 'data-upload-direct-endpoint=""')
            self.assertEqual(self.init(("a.png", "image/png", png())).status_code, 404)


class VerificariTest(Baza):
    def test_marimea_reala_diferita_de_cea_declarata(self):
        instr = self.init(("a.png", "image/png", 5000)).json()["items"][0]
        self.urca(instr, png())  # mai mic decât cele 5000 de octeți declarați (alt fișier decât cel validat)
        r = self.confirma({"id": instr["id"]})
        self.assertEqual(r.status_code, 400)
        self.assertFalse(GalleryMedia.toate.filter(pk=instr["id"]).exists())
        self.assertFalse(self.exista_in_s3(f"gallery/{self.inv.pk}/"))

    def test_continut_fals_e_respins_si_sters_din_r2(self):
        """B56 pe R2: HTML declarat image/jpeg — nu apare în galerie, obiectul dispare din bucket."""
        html = b"<html><script>alert(1)</script></html>"
        instr = self.init(("poza.jpg", "image/jpeg", html)).json()["items"][0]
        self.urca(instr, html)
        self.confirma({"id": instr["id"]})
        media = GalleryMedia.toate.get(pk=instr["id"])
        self.assertEqual(media.stare, GalleryMedia.STARE_RESPINS)
        self.assertFalse(self.exista_in_s3(f"gallery/{self.inv.pk}/"))

    def test_fisier_care_nu_a_ajuns(self):
        instr = self.init(("a.png", "image/png", png())).json()["items"][0]
        self.assertEqual(self.confirma({"id": instr["id"]}).status_code, 400)
        self.assertFalse(GalleryMedia.toate.exists())

    def test_multipart_cu_parti_lipsa(self):
        with mock.patch.object(galerie_direct, "PRAG_MULTIPART", MB), mock.patch.object(galerie_direct, "PARTE",
                                                                                         5 * MB):
            instr = self.init(("v.mp4", "video/mp4", 5 * MB + 100)).json()["items"][0]
            r = self.confirma({"id": instr["id"], "parts": [{"PartNumber": 1, "ETag": '"x"'}]})
        self.assertEqual(r.status_code, 400)
        self.assertFalse(GalleryMedia.toate.exists())

    def test_validari_pe_fisier(self):
        r = self.init(("a.html", "text/html", 10), ("mare.jpg", "image/jpeg", 26 * MB),
                      ("film.mp4", "video/mp4", 501 * MB), ("gol.png", "image/png", 0),
                      ("ok.mp4", "video/mp4", 400 * MB), ("%%%", "image/png", 10))
        self.assertEqual(r.status_code, 200)
        self.assertEqual([i["index"] for i in r.json()["items"]], [4, 5])  # video de 400 MB: acceptat
        self.assertTrue(GalleryMedia.toate.get(pk=r.json()["items"][1]["id"]).file.name.endswith("-fisier"))
        erori = " | ".join(r.json()["errors"])
        for text in ("format neacceptat", "limita de 25 MB", "limita de 500 MB", "gol"):
            self.assertIn(text, erori)

    def test_cererea_intreaga(self):
        self.assertEqual(self.init().status_code, 400)
        r = self.init(*[(f"{i}.png", "image/png", 10) for i in range(11)])
        self.assertIn("cel mult 10", r.json()["error"])

    def test_cota_rezervata_la_initiere(self):
        with mock.patch.object(pachete, "GALERIE_MB", 1):  # 1 MB în pachet
            self.assertEqual(self.init(("a.png", "image/png", 600 * 1024)).status_code, 200)
            r = self.init(("b.png", "image/png", 600 * 1024))  # prima e încă „incarcare”, dar ocupă loc
        self.assertEqual((r.status_code, r.json()["error"]), (400, "Galeria a atins spațiul inclus în pachet."))
        self.assertEqual(GalleryMedia.toate.count(), 1)


class DrepturiTest(Baza):
    def test_invitat_fara_token_sau_fara_drept_de_upload(self):
        self.assertEqual(self.init(("a.png", "image/png", 10), token="").status_code, 403)
        GalleryAccessToken.objects.filter(pk=self.token.pk).update(allow_upload=False)
        self.assertEqual(self.init(("a.png", "image/png", 10)).status_code, 403)

    @override_settings(TURNSTILE_SECRET_KEY="2x0000000000000000000000000000000AA")
    def test_turnstile_la_initiere(self):
        with mock.patch("core.services.turnstile.requests.post") as cf:
            cf.return_value.json.return_value = {"success": False}
            r = self.init(("a.png", "image/png", 10), **{"cf-turnstile-response": "x"})
        self.assertEqual(r.status_code, 400)
        self.assertFalse(GalleryMedia.toate.exists())

    def test_nimeni_nu_confirma_sau_anuleaza_fisierul_altcuiva(self):
        instr = self.init(("a.png", "image/png", png())).json()["items"][0]
        self.urca(instr, png())
        GalleryAccessToken.objects.create(invitation=self.inv, token="tok-maria", allow_upload=True)
        alt_client = self.client_class()
        self.assertEqual(self.confirma({"id": instr["id"]}, token="tok-maria", client=alt_client).status_code, 400)
        self.post("galerie_upload_direct_anuleaza", {"token": "tok-maria", "ids": [instr["id"]]}, client=alt_client)
        organizator = self.client_class()
        organizator.force_login(self.owner)
        self.assertEqual(self.confirma({"id": instr["id"]}, token="", client=organizator).status_code, 400)
        self.assertEqual(GalleryMedia.toate.get(pk=instr["id"]).stare, GalleryMedia.STARE_INCARCARE)

    def test_incarcari_oprite_refuza_initierea(self):  # B92
        Invitatie.objects.filter(pk=self.inv.pk).update(galerie_incarcari_oprite=True)
        r = self.init(("a.png", "image/png", 10))
        self.assertEqual(r.status_code, 403)
        self.assertIn("oprit încărcările", r.json()["error"])

    def test_invitatul_intrat_prin_qr_incarca_direct_cu_tokenul_din_cookie(self):  # B92
        cod = galerie_cod.cod_galerie(self.inv)
        self.client.get(reverse("galerie_publica", kwargs={"slug_or_id": self.inv.link_personalizat}), {"cod": cod})
        self.assertEqual(self.post("galerie_publica_intra", {"nume": "Maria"}).status_code, 200)
        instr = self.init(("a.png", "image/png", png()), token="").json()["items"][0]
        self.urca(instr, png())
        self.assertEqual(self.confirma({"id": instr["id"]}, token="").status_code, 200)
        self.assertEqual(GalleryMedia.toate.get(pk=instr["id"]).access_token.guest_name, "Maria")

    def test_fara_galerie_in_pachet(self):
        esential = creeaza_invitatie(self.owner, slug="esential", cu_poze=False, pachet="esential")
        self.client.force_login(self.owner)
        r = self.post("galerie_upload_direct_init", {"files": [{"name": "a.png", "type": "image/png", "size": 9}]},
                      inv=esential)
        self.assertEqual(r.status_code, 402)
        r = self.post("galerie_upload_direct_init", {"files": []}, client=self.client_class(), inv=esential)
        self.assertEqual(r.status_code, 404)  # pentru invitați, galeria „nu există”


class CuratenieTest(Baza):
    def test_anularea_elibereaza_cota_imediat(self):
        instr = self.init(("a.png", "image/png", png())).json()["items"][0]
        r = self.post("galerie_upload_direct_anuleaza", {"token": "tok-ion", "ids": [instr["id"]]})
        self.assertEqual(r.json(), {"anulate": 1})
        self.assertFalse(GalleryMedia.toate.exists())

    def test_uploadurile_abandonate_peste_24h_sunt_sterse(self):
        vechi, recent = (self.init((f"{n}.png", "image/png", png())).json()["items"][0] for n in ("v", "r"))
        for instr in (vechi, recent):
            self.urca(instr, png())
        procesat = self.init(("p.png", "image/png", png())).json()["items"][0]
        self.urca(procesat, png())
        self.confirma({"id": procesat["id"]})
        acum = timezone.now()
        GalleryMedia.toate.filter(pk__in=[vechi["id"], procesat["id"]]).update(created_at=acum - timedelta(hours=25))
        cheie_veche = GalleryMedia.toate.get(pk=vechi["id"]).file.name

        self.assertEqual(galerie_direct.curata_abandonate(), 1)
        self.assertFalse(GalleryMedia.toate.filter(pk=vechi["id"]).exists())
        self.assertFalse(self.exista_in_s3(cheie_veche))
        self.assertTrue(GalleryMedia.toate.filter(pk=recent["id"]).exists())
        self.assertEqual(GalleryMedia.toate.get(pk=procesat["id"]).stare, GalleryMedia.STARE_GATA)

    def test_jobul_e_pe_beat(self):
        taskuri = {v["task"] for v in settings.CELERY_BEAT_SCHEDULE.values()}
        self.assertIn("core.tasks.curata_uploaduri_abandonate", taskuri)
