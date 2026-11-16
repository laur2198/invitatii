"""Zonele de stocare R2 (core/stocare.py): publică (URL stabil, fără semnătură) și privată (URL semnat, 1h).

R2 configurat ca în prod, cu chei false: URL-urile (inclusiv cele semnate) se generează local, fără rețea.
"""
from urllib.parse import parse_qs, urlparse

from django.apps import apps
from django.db import models
from django.test import TestCase, override_settings
from django.urls import reverse

from core.models import BudgetCategory, BudgetItem, GalleryMedia, Invitatie, Profile
from core.stocare import ZONA_PRIVATA, ZONA_PUBLICA, ZonaStocare

from .helpers import creeaza_invitatie, creeaza_user
from .runner import STORAGES_TEST

R2 = {"endpoint_url": "https://contfals.r2.cloudflarestorage.com", "access_key": "cheie-falsa",
      "secret_key": "secret-fals", "region_name": "auto", "signature_version": "s3v4", "default_acl": None}
STORAGES_R2 = {
    **STORAGES_TEST,
    "public": {"BACKEND": "storages.backends.s3.S3Storage", "OPTIONS": {
        **R2, "bucket_name": "fiori-public", "custom_domain": "media.fioriuniti.ro", "querystring_auth": False}},
    "privat": {"BACKEND": "storages.backends.s3.S3Storage", "OPTIONS": {
        **R2, "bucket_name": "fiori-privat", "querystring_auth": True, "querystring_expire": 3600}},
}
PUBLICE = {("Invitatie", c) for c in (
    "imagine_coperta", "mireasa_poza", "mire_poza", "nas_poza", "nasa_poza", "parinti_mireasa_mama_poza",
    "parinti_mireasa_tata_poza", "parinti_mire_mama_poza", "parinti_mire_tata_poza", "civila_poza_locatie",
    "religioasa_poza_locatie", "petrecere_poza_locatie")} | {("ArticolBlog", "imagine"), ("Templates", "imagine")}
PRIVATE = {("GalleryMedia", "file"), ("GalleryMedia", "fisier_web"), ("BudgetItem", "attachment"),
           ("Profile", "avatar")}


def _semnat(url: str) -> bool:
    return "X-Amz-Signature" in parse_qs(urlparse(url).query)


class ZoneCampuriTest(TestCase):
    def test_fiecare_camp_de_fisier_are_zona_explicita(self):
        """Un câmp nou fără zonă ar ajunge în „default” (privat) fără să se fi decis asta."""
        gasite = {}
        for model in apps.get_app_config("core").get_models():
            for camp in model._meta.fields:
                if isinstance(camp, models.FileField):
                    gasite[(model.__name__, camp.name)] = camp.storage
        self.assertEqual(set(gasite), PUBLICE | PRIVATE, "câmp de fișier nou: alege-i zona în core/stocare.py")
        for cheie, zona in gasite.items():
            with self.subTest(camp=cheie):
                self.assertIsInstance(zona, ZonaStocare)
                self.assertEqual(zona, ZONA_PUBLICA if cheie in PUBLICE else ZONA_PRIVATA)


@override_settings(STORAGES=STORAGES_R2, SITE_URL="https://fioriuniti.ro")
class UrlR2Test(TestCase):
    def setUp(self):
        self.owner = creeaza_user("ana")
        self.inv = creeaza_invitatie(self.owner, cu_poze=False)
        Invitatie.objects.filter(pk=self.inv.pk).update(imagine_coperta="cover/ana-mihai.jpg")
        self.inv.refresh_from_db()

    def test_imaginea_og_a_invitatiei_are_url_public_fara_semnatura(self):
        url = self.inv.imagine_coperta.url
        self.assertEqual(url, "https://media.fioriuniti.ro/cover/ana-mihai.jpg")
        self.assertFalse(_semnat(url))
        pagina = self.client.get(reverse("inv_publica", kwargs={"slug_or_id": self.inv.link_personalizat}))
        self.assertContains(pagina, '<meta property="og:image" content="https://media.fioriuniti.ro/cover/ana-mihai.jpg">',
                            html=False)

    def test_media_din_galerie_au_url_semnat_care_expira(self):
        media = GalleryMedia.objects.create(invitation=self.inv, owner=self.owner, file="gallery/x/poza.jpg")
        url = media.file.url
        self.assertTrue(_semnat(url))
        self.assertEqual(parse_qs(urlparse(url).query)["X-Amz-Expires"], ["3600"])
        self.assertNotIn("media.fioriuniti.ro", url)
        self.assertIn("fiori-privat", url)

    def test_chitante_si_avatare_semnate(self):
        categorie = BudgetCategory.objects.create(event=self.inv, name="Flori")
        chitanta = BudgetItem.objects.create(category=categorie, title="Buchet", attachment="budget/receipts/f.pdf")
        avatar = Profile.objects.get(user=self.owner)
        for url in (chitanta.attachment.url, avatar.avatar.url):
            with self.subTest(url=url):
                self.assertTrue(_semnat(url))


class UrlAbsolutTest(TestCase):
    @override_settings(SITE_URL="https://fioriuniti.ro/")
    def test_filtru(self):
        from core.templatetags.url_absolut import url_absolut
        self.assertEqual(url_absolut("/media/cover/a.jpg"), "https://fioriuniti.ro/media/cover/a.jpg")
        self.assertEqual(url_absolut("https://media.fioriuniti.ro/a.jpg"), "https://media.fioriuniti.ro/a.jpg")
        self.assertEqual(url_absolut(""), "")
