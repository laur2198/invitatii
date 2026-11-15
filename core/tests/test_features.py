"""Feature flags (core/features.py) — B13: exportul JPG/PDF ascuns la lansare."""
from unittest import mock

from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse

from core import features

from .helpers import creeaza_invitatie, creeaza_user


class FlagsTest(SimpleTestCase):
    def test_export_invitatie_e_oprit_implicit(self):
        self.assertFalse(features.activ("export_invitatie"))

    @override_settings(FEATURE_FLAGS={"export_invitatie": True})
    def test_poate_fi_pornit_din_settings(self):
        self.assertTrue(features.activ("export_invitatie"))

    def test_flag_necunoscut_e_eroare(self):
        with self.assertRaises(KeyError):
            features.activ("nu-exista")


class ExportInvitatieTest(TestCase):
    def setUp(self):
        self.user = creeaza_user("ana")
        self.inv = creeaza_invitatie(self.user, cu_poze=False)
        self.client.force_login(self.user)

    def test_flag_oprit_rutele_dau_404(self):
        for nume in ("export_jpg", "export_pdf"):
            with self.subTest(ruta=nume):
                response = self.client.get(reverse(nume, args=[self.inv.id]))
                self.assertEqual(response.status_code, 404)

    def test_flag_oprit_butoanele_sunt_ascunse(self):
        for url in (reverse("invitatie_hub", args=[self.inv.id]),
                    f"{reverse('edit')}?inv={self.inv.id}"):
            with self.subTest(pagina=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertNotContains(response, reverse("export_jpg", args=[self.inv.id]))
                self.assertNotContains(response, reverse("export_pdf", args=[self.inv.id]))

    @override_settings(FEATURE_FLAGS={"export_invitatie": True})
    def test_flag_pornit_butoanele_apar(self):
        response = self.client.get(reverse("invitatie_hub", args=[self.inv.id]))
        self.assertContains(response, reverse("export_jpg", args=[self.inv.id]))

    @override_settings(FEATURE_FLAGS={"export_invitatie": True})
    def test_flag_pornit_ruta_ajunge_la_view(self):
        # Playwright nu e instalat (intenționat); dovedim doar că decoratorul lasă cererea să treacă.
        with mock.patch.dict("sys.modules", {"playwright": None, "playwright.sync_api": None}):
            with self.assertRaises(ImportError):
                self.client.get(reverse("export_jpg", args=[self.inv.id]))
