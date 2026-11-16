"""B40: CSP în formatul django-csp 4.0, cu nonce, în mod REPORT-ONLY, raportat la /csp-report/."""
import json
import re
from unittest import mock

from django.conf import settings
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

RAPORT = {"csp-report": {
    "document-uri": "https://fioriuniti.ro/inv/ana-si-mihai/?token=SECRET123",
    "violated-directive": "script-src-attr", "effective-directive": "script-src-attr",
    "blocked-uri": "inline", "source-file": "https://fioriuniti.ro/static/x.js?v=1", "line-number": 12,
}}


class AntetCspTest(TestCase):
    def test_report_only_cu_nonce_si_raportare(self):
        r = self.client.get(reverse("home"))
        antet = r["Content-Security-Policy-Report-Only"]
        self.assertNotIn("Content-Security-Policy", r.headers.keys() - {"Content-Security-Policy-Report-Only"})
        self.assertIn("report-uri /csp-report/", antet)
        self.assertIn("object-src 'none'", antet)
        nonce = re.search(r"script-src 'self' 'nonce-([^']+)'", antet).group(1)
        self.assertIn(f'nonce="{nonce}"', r.content.decode())  # același nonce în <script nonce=…>

    def test_style_src_fara_nonce(self):
        """Cu nonce în style-src, browserele ignoră 'unsafe-inline' → ar bloca style="…"."""
        antet = self.client.get(reverse("home"))["Content-Security-Policy-Report-Only"]
        style = re.search(r"style-src ([^;]+)", antet).group(1)
        self.assertNotIn("nonce-", style)
        self.assertIn("'unsafe-inline'", style)

    def test_fara_setari_in_formatul_vechi(self):
        vechi = [n for n in dir(settings) if n.startswith("CSP_") and n != "CSP_RAPORT_URL"]
        self.assertEqual(vechi, [], "django-csp 4 ignoră CSP_*: folosește CONTENT_SECURITY_POLICY_REPORT_ONLY")


class RaportCspTest(TestCase):
    url = "/csp-report/"

    def _trimite(self, corp, **extra):
        return self.client.post(self.url, corp, content_type="application/csp-report", **extra)

    def test_raport_logat_fara_query_string(self):
        with self.assertLogs("core.csp", "WARNING") as jurnal:
            r = self._trimite(json.dumps(RAPORT))
        self.assertEqual(r.status_code, 204)
        mesaj = jurnal.output[0]
        self.assertIn("directiva=script-src-attr", mesaj)
        self.assertIn("pagina=/inv/ana-si-mihai/", mesaj)
        self.assertNotIn("SECRET123", mesaj)
        self.assertNotIn("v=1", mesaj)

    def test_rapoarte_invalide(self):
        self.assertEqual(self._trimite("nu e json").status_code, 400)
        self.assertEqual(self._trimite(json.dumps({"csp-report": "x"})).status_code, 400)
        self.assertEqual(self._trimite("x" * (17 * 1024)).status_code, 413)
        self.assertEqual(self.client.get(self.url).status_code, 405)

    @override_settings(RATELIMIT_ENABLE=True)
    def test_limita_de_rapoarte(self):
        cache.clear()
        with mock.patch("django_ratelimit.core.time.time", return_value=1_800_000_000), \
                self.assertLogs("core.csp", "WARNING") as jurnal:
            for _ in range(125):
                self.assertEqual(self._trimite(json.dumps(RAPORT)).status_code, 204)
        self.assertEqual(len(jurnal.output), 120)
