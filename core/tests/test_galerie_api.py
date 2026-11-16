"""API-urile galeriei: mesaj, acces cu token, media, guestbook, moderare, cereri de ștergere, ZIP, parolă (B58)."""
import io
import json
import shutil
import tempfile
import zipfile

from django.contrib.auth.hashers import make_password
from django.core.files.base import ContentFile
from django.test import TestCase, override_settings
from django.urls import reverse

from core.models import ActivityLog, CerereStergere, GalleryAccessToken, GalleryMedia, GuestbookMessage, Invitatie

from .helpers import creeaza_invitatie, creeaza_user

MEDIA_TEMP = tempfile.mkdtemp(prefix="fioriuniti-test-galerie-api-")


class BazaGalerie(TestCase):
    def setUp(self):
        self.owner = creeaza_user("ana")
        self.inv = creeaza_invitatie(self.owner, cu_poze=False)
        self.slug = self.inv.link_personalizat

    def url(self, nume, **extra):
        return reverse(nume, kwargs={"slug_or_id": self.slug, **extra})

    def post_json(self, nume, date, **extra):
        return self.client.post(self.url(nume, **extra), json.dumps(date), content_type="application/json")

    def media(self, **campuri):
        return GalleryMedia.objects.create(invitation=self.inv, owner=self.owner, file="g/a.jpg", **campuri)


class MesajTest(BazaGalerie):
    def test_doar_proprietarul_si_validare(self):
        self.client.force_login(creeaza_user("altul"))
        self.assertEqual(self.post_json("galerie_publica_message_api", {"message": "x"}).status_code, 403)
        self.client.force_login(self.owner)
        r = self.client.post(self.url("galerie_publica_message_api"), "nu e json", content_type="application/json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(self.post_json("galerie_publica_message_api", {"message": "  "}).status_code, 400)
        self.assertEqual(self.post_json("galerie_publica_message_api", {"message": "x" * 281}).status_code, 400)
        r = self.post_json("galerie_publica_message_api", {"message": " Mulțumim! "})
        self.assertEqual(r.json(), {"ok": True, "message": "Mulțumim!"})
        self.inv.refresh_from_db()
        self.assertEqual(self.inv.gallery_guest_message, "Mulțumim!")


class AccesTokenTest(BazaGalerie):
    def _acces(self, token):
        return self.post_json("galerie_publica_access_api", {"token": token}).json()

    def test_stari(self):
        self.assertEqual(self._acces("")["status"], "MISSING_TOKEN")
        self.assertEqual(self._acces("nu-exista")["status"], "INVALID")
        token = GalleryAccessToken.objects.create(invitation=self.inv, token="t", guest_name="Ion", allow_upload=True)
        self.assertEqual(self._acces("t"), {"status": "ALLOWED", "guest_name": "Ion", "can_upload": True,
                                            "has_token": True})
        token.refresh_from_db()
        self.assertIsNotNone(token.last_used_at)
        for status, asteptat in ((GalleryAccessToken.STATUS_RSVP_NO, "RSVP_NO"),
                                 (GalleryAccessToken.STATUS_NOT_PRESENT, "NOT_PRESENT"),
                                 (GalleryAccessToken.STATUS_REVOKED, "INVALID")):
            GalleryAccessToken.objects.filter(pk=token.pk).update(status=status)
            with self.subTest(status=status):
                self.assertEqual(self._acces("t"), {"status": asteptat, "guest_name": "Ion",
                                                       "can_upload": False, "has_token": False})

    def test_corp_invalid_si_proprietar(self):
        r = self.client.post(self.url("galerie_publica_access_api"), "[1]", content_type="application/json")
        self.assertEqual(r.json()["status"], "MISSING_TOKEN")
        self.client.force_login(self.owner)
        self.assertEqual(self._acces(""), {"status": "ALLOWED", "guest_name": "", "can_upload": True,
                                            "has_token": False})


class MediaApiTest(BazaGalerie):
    def test_paginare_si_inexistenta(self):
        self.media(approved=True)
        self.media(approved=False)
        r = self.client.get(self.url("galerie_publica_media_api"), {"page": "x"})
        self.assertEqual((r.json()["page"], r.json()["total"], len(r.json()["items"])), (1, 1, 1))
        r = self.client.get(reverse("galerie_publica_media_api", kwargs={"slug_or_id": "nu-exista"}))
        self.assertEqual(r.status_code, 404)


class ParolaGalerieTest(BazaGalerie):
    """B58: galeria unei invitații cu parolă nu se vede înainte de deblocare."""

    def setUp(self):
        super().setUp()
        Invitatie.objects.filter(pk=self.inv.pk).update(access_password=make_password("secret"))
        self.media(approved=True)
        GuestbookMessage.objects.create(invitation=self.inv, autor_nume="Ion", mesaj="Bravo", approved=True)

    def test_blocata_pentru_vizitator(self):
        r = self.client.get(self.url("galerie_publica"))
        self.assertRedirects(r, self.url("inv_publica"), fetch_redirect_response=False)
        self.assertEqual(self.client.get(self.url("galerie_publica_media_api")).status_code, 403)
        self.assertEqual(self.client.get(self.url("galerie_guestbook")).status_code, 403)
        self.assertEqual(self.post_json("galerie_guestbook", {"autor_nume": "X", "mesaj": "spam"}).status_code, 403)

    def test_deblocata_dupa_parola(self):
        self.client.post(self.url("inv_publica"), {"_pw_check": "1", "access_password": "secret"})
        r = self.client.get(self.url("galerie_publica"))
        self.assertEqual((r.status_code, len(r.context["media_json"])), (200, 1))
        self.assertEqual(self.client.get(self.url("galerie_publica_media_api")).json()["total"], 1)
        self.assertEqual(self.client.get(self.url("galerie_guestbook")).json()["count"], 1)

    def test_proprietarul_nu_are_nevoie_de_parola(self):
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(self.url("galerie_publica")).status_code, 200)


class GuestbookTest(BazaGalerie):
    def test_mesaj_nou_si_vizibilitate(self):
        self.assertEqual(self.post_json("galerie_guestbook", {"autor_nume": "", "mesaj": "x"}).status_code, 400)
        self.assertEqual(self.post_json("galerie_guestbook", {"autor_nume": "Ion", "mesaj": " "}).status_code, 400)
        r = self.client.post(self.url("galerie_guestbook"), "{", content_type="application/json")
        self.assertEqual(r.status_code, 400)
        r = self.post_json("galerie_guestbook", {"autor_nume": "Ion", "mesaj": "Bravo", "autor_email": "i@x.ro"})
        mesaj = GuestbookMessage.objects.get(pk=r.json()["id"])
        self.assertFalse(mesaj.approved)
        self.assertEqual(self.client.get(self.url("galerie_guestbook")).json()["count"], 0)
        self.client.force_login(self.owner)
        date = self.client.get(self.url("galerie_guestbook")).json()
        self.assertEqual((date["count"], date["pending_count"]), (1, 1))

    def test_moderare_si_print(self):
        mesaj = GuestbookMessage.objects.create(invitation=self.inv, autor_nume="Ion", mesaj="Bravo")
        nume = "galerie_guestbook_modereaza"
        self.client.force_login(creeaza_user("altul"))
        self.assertEqual(self.post_json(nume, {"action": "approve"}, mesaj_pk=mesaj.pk).status_code, 403)
        self.assertEqual(self.client.get(reverse("galerie_guestbook_print", args=[self.inv.pk])).status_code, 404)
        self.client.force_login(self.owner)
        self.assertEqual(self.post_json(nume, {"action": "x"}, mesaj_pk=mesaj.pk).status_code, 400)
        self.assertEqual(self.post_json(nume, {"action": "approve"}, mesaj_pk=999).status_code, 404)
        self.assertEqual(self.post_json(nume, {"action": "approve"}, mesaj_pk=mesaj.pk).json()["status"], "approved")
        r = self.client.get(reverse("galerie_guestbook_print", args=[self.inv.pk]))
        self.assertEqual((r.status_code, r.context["total"]), (200, 1))
        self.assertEqual(self.post_json(nume, {"action": "delete"}, mesaj_pk=mesaj.pk).json()["status"], "deleted")
        self.assertFalse(GuestbookMessage.objects.exists())


class ModerareTest(BazaGalerie):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.owner)

    def test_aprobare_respingere(self):
        a, b = self.media(approved=False), self.media(approved=False)
        self.assertEqual(self.post_json("galerie_moderare", {"media_id": str(a.id), "action": "x"}).status_code, 400)
        self.assertEqual(self.post_json("galerie_moderare", {"media_id": "abc", "action": "approve"}).status_code, 404)
        self.assertEqual(self.client.get(self.url("galerie_pending")).json()["count"], 2)
        self.post_json("galerie_moderare", {"media_id": str(a.id), "action": "approve"})
        self.post_json("galerie_moderare", {"media_id": str(b.id), "action": "reject"})
        a.refresh_from_db()
        self.assertTrue(a.approved)
        self.assertFalse(GalleryMedia.objects.filter(pk=b.pk).exists())
        self.assertEqual(ActivityLog.objects.filter(invitation=self.inv).count(), 2)

    def test_auto_aprobare_si_acces_strain(self):
        r = self.post_json("galerie_auto_aprobare", {"enabled": True})
        self.assertTrue(r.json()["gallery_auto_approve"])
        r = self.client.post(self.url("galerie_auto_aprobare"), "x", content_type="application/json")
        self.assertEqual(r.status_code, 400)
        self.client.force_login(creeaza_user("altul"))
        for nume in ("galerie_moderare", "galerie_auto_aprobare"):
            self.assertEqual(self.post_json(nume, {}).status_code, 403)
        for nume in ("galerie_pending", "galerie_cereri_list"):
            self.assertEqual(self.client.get(self.url(nume)).status_code, 403)


class CereriStergereTest(BazaGalerie):
    def test_flux_complet(self):
        media = self.media(approved=True)
        nume = "galerie_cerere_stergere"
        self.assertEqual(self.post_json(nume, {"media_id": "abc", "nume": "Ion"}).status_code, 404)
        self.assertEqual(self.post_json(nume, {"media_id": str(media.id), "nume": " "}).status_code, 400)
        r = self.post_json(nume, {"media_id": str(media.id), "nume": "Ion", "motiv_cod": "inventat"})
        cerere = CerereStergere.objects.get(pk=r.json()["cerere_id"])
        self.assertEqual(cerere.motiv_cod, CerereStergere.MOTIV_ALTUL)

        self.client.force_login(self.owner)
        lista = self.client.get(self.url("galerie_cereri_list"), {"status": CerereStergere.STATUS_PENDING}).json()
        self.assertEqual(lista["count"], 1)
        procesa = "galerie_cerere_stergere_procesa"
        self.assertEqual(self.post_json(procesa, {"action": "x"}, cerere_pk=cerere.pk).status_code, 400)
        r = self.post_json(procesa, {"action": "approve", "mesaj": "Ok"}, cerere_pk=cerere.pk)
        self.assertEqual(r.json(), {"ok": True, "status": "approved", "item_sters": True})
        self.assertFalse(GalleryMedia.objects.filter(pk=media.pk).exists())

    def test_respingere(self):
        media = self.media(approved=True)
        cerere = CerereStergere.objects.create(item_galerie=media, solicitat_de_nume="Ion")
        self.client.force_login(self.owner)
        r = self.post_json("galerie_cerere_stergere_procesa", {"action": "reject"}, cerere_pk=cerere.pk)
        self.assertEqual(r.json()["item_sters"], False)
        self.assertEqual(self.post_json("galerie_cerere_stergere_procesa", {"action": "reject"},
                                        cerere_pk=cerere.pk).status_code, 404)  # deja procesată


@override_settings(MEDIA_ROOT=MEDIA_TEMP)
class ZipTest(BazaGalerie):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.addClassCleanup(shutil.rmtree, MEDIA_TEMP, ignore_errors=True)

    def _cu_fisier(self, **campuri):
        media = GalleryMedia(invitation=self.inv, owner=self.owner, approved=True, **campuri)
        media.file.save("p.jpg", ContentFile(b"jpeg"), save=False)
        media.save()
        return media

    def _nume_din_zip(self, raspuns):
        return zipfile.ZipFile(io.BytesIO(raspuns.content)).namelist()

    def test_organizator(self):
        self._cu_fisier(original_name="nunta.png", uploader_name="Ion Pop")
        GalleryMedia.objects.create(invitation=self.inv, owner=self.owner, approved=True, file="lipsa/x.jpg")
        url = reverse("galerie_download_zip", args=[self.inv.pk])
        self.client.force_login(creeaza_user("altul"))
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.force_login(self.owner)
        r = self.client.get(url)
        self.assertEqual(r["Content-Type"], "application/zip")
        nume = self._nume_din_zip(r)
        self.assertEqual(len(nume), 1)  # fișierul lipsă e sărit
        self.assertIn("_Ion_Pop_", nume[0])
        self.assertTrue(nume[0].endswith(".png"))

    def test_invitat(self):
        url = self.url("galerie_download_zip_guest")
        self.assertEqual(self.client.get(url).status_code, 403)
        self.assertEqual(self.client.get(url, {"token": "x"}).status_code, 403)
        token = GalleryAccessToken.objects.create(invitation=self.inv, token="t", guest_name="Ion Pop")
        self.assertEqual(self.client.get(url, {"token": "t"}).status_code, 404)
        self._cu_fisier(access_token=token)
        self._cu_fisier(uploader_name="Ion Pop")  # același nume, alt invitat (B61): nu intră în ZIP
        r = self.client.get(url, {"token": "t"})
        self.assertEqual((r.status_code, len(self._nume_din_zip(r))), (200, 1))
        self.assertIn("pozele-mele-ana-si-mihai-ion-pop.zip", r["Content-Disposition"])


@override_settings(MEDIA_ROOT=MEDIA_TEMP)
class StergereFisiereTest(BazaGalerie):
    """B95: respingerea și cererea de ștergere aprobată ștergeau doar rândul — fișierul rămânea în stocare."""
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.addClassCleanup(shutil.rmtree, MEDIA_TEMP, ignore_errors=True)

    def setUp(self):
        super().setUp()
        self.client.force_login(self.owner)

    def _cu_fisiere(self, **campuri):
        media = GalleryMedia(invitation=self.inv, owner=self.owner, **campuri)
        media.file.save("p.jpg", ContentFile(b"jpeg"), save=False)
        media.fisier_web.save("p-web.jpg", ContentFile(b"web"), save=False)
        media.save()
        return media, [media.file.name, media.fisier_web.name]

    def _exista(self, nume):
        return GalleryMedia.file.field.storage.exists(nume)

    def test_respingerea_sterge_si_fisierele(self):
        media, nume = self._cu_fisiere(approved=False)
        with self.captureOnCommitCallbacks(execute=True):
            self.post_json("galerie_moderare", {"media_id": str(media.id), "action": "reject"})
        self.assertFalse(any(self._exista(n) for n in nume))

    def test_cererea_de_stergere_aprobata_sterge_si_fisierele(self):
        media, nume = self._cu_fisiere(approved=True)
        cerere = CerereStergere.objects.create(item_galerie=media, solicitat_de_nume="Ion")
        with self.captureOnCommitCallbacks(execute=True):
            self.post_json("galerie_cerere_stergere_procesa", {"action": "approve"}, cerere_pk=cerere.pk)
        self.assertFalse(GalleryMedia.toate.filter(pk=media.pk).exists())
        self.assertFalse(any(self._exista(n) for n in nume))
