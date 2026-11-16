"""Baza testelor în browser real (Chromium prin Playwright), pe un live server cu statice.

Rulează în CI (Playwright + Chromium instalate în workflow) și local, unde există un Chromium Playwright.
Fără Playwright sau fără browser, testele sunt sărite cu motivul afișat (nu trec pe tăcute).
"""
import os
import unittest

from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.urls import reverse

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover — CI îl instalează din requirements-dev.txt
    sync_playwright = None


@unittest.skipIf(sync_playwright is None, "playwright lipsește (pip install -r requirements-dev.txt)")
class BrowserTestCase(StaticLiveServerTestCase):
    VIEWPORT = {"width": 390, "height": 844}  # telefon

    @classmethod
    def setUpClass(cls):
        # Playwright (sync) rulează un event loop în firul testului; ORM-ul Django ar refuza apelurile.
        os.environ["DJANGO_ALLOW_ASYNC_UNSAFE"] = "true"
        super().setUpClass()
        cls._pw = sync_playwright().start()
        try:
            cls.browser = cls._pw.chromium.launch()
        except Exception as eroare:  # browserul lipsește: sărit explicit, cu motiv
            cls._pw.stop()
            super().tearDownClass()
            raise unittest.SkipTest(f"Chromium pentru Playwright indisponibil: {eroare}") from eroare

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls._pw.stop()
        super().tearDownClass()

    def setUp(self):
        self.context = self.browser.new_context(viewport=self.VIEWPORT)
        self.page = self.context.new_page()

    def tearDown(self):
        self.context.close()

    def _url(self, nume, slug):
        return self.live_server_url + reverse(nume, kwargs={"slug_or_id": slug})

    def _logheaza(self, user):
        """Sesiunea userului în browser (fără formularul de login)."""
        self.client.force_login(user)
        cookie = self.client.cookies["sessionid"]
        self.context.add_cookies([{"name": "sessionid", "value": cookie.value, "url": self.live_server_url}])
