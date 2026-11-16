"""Staging: parolă (Basic Auth) pe tot, cu excepțiile tehnice; noindex pe orice răspuns; robots.txt închis."""
import base64

from django.conf import settings
from django.test import TestCase, override_settings

MIDDLEWARE_STAGING = [settings.MIDDLEWARE[0], "core.middleware_staging.ProtectieStaging", *settings.MIDDLEWARE[1:]]


def _basic(utilizator, parola):
    return "Basic " + base64.b64encode(f"{utilizator}:{parola}".encode()).decode()


@override_settings(MIDDLEWARE=MIDDLEWARE_STAGING, STAGING=True, STAGING_UTILIZATOR="echipa",
                   STAGING_PAROLA="Cuv@nt-lung")
class StagingTest(TestCase):
    def test_fara_parola_401_cu_noindex(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 401)
        self.assertIn('Basic realm="Fiori Uniti staging"', r["WWW-Authenticate"])
        self.assertEqual(r["X-Robots-Tag"], "noindex, nofollow, noarchive")

    def test_cu_parola_corecta(self):
        r = self.client.get("/", HTTP_AUTHORIZATION=_basic("echipa", "Cuv@nt-lung"))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r["X-Robots-Tag"], "noindex, nofollow, noarchive")

    def test_parola_sau_antet_gresit(self):
        for antet in (_basic("echipa", "gresit"), _basic("altul", "Cuv@nt-lung"), "Basic !!!nu-e-base64", "Bearer x"):
            with self.subTest(antet=antet):
                self.assertEqual(self.client.get("/", HTTP_AUTHORIZATION=antet).status_code, 401)

    def test_exceptii_tehnice_fara_parola_dar_cu_noindex(self):
        r = self.client.get("/healthz/")
        self.assertEqual((r.status_code, r["X-Robots-Tag"]), (200, "noindex, nofollow, noarchive"))
        self.assertNotEqual(self.client.post("/stripe/webhook/", "{}", content_type="application/json").status_code,
                            401)
        self.assertEqual(self.client.post("/csp-report/", "{}", content_type="application/csp-report").status_code,
                         204)

    def test_robots_inchis(self):
        r = self.client.get("/robots.txt")
        self.assertEqual((r.status_code, r.content.decode()), (200, "User-agent: *\nDisallow: /\n"))


class ProductieFaraProtectieTest(TestCase):
    def test_productia_nu_are_parola_nici_noindex_global(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertNotIn("X-Robots-Tag", r)
