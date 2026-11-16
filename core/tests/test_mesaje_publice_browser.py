"""Mesajele de pe paginile publice, verificate în browser real (Chromium, Playwright):
vizibile lângă formular, rămân până le închide invitatul (fără auto-dismiss), au role alert/status.

Rulează în CI (Playwright + Chromium instalate în workflow) și local, unde există un Chromium Playwright.
Fără Playwright sau fără browser, testul e sărit cu motivul afișat (nu trece pe tăcute).
"""
import os
import unittest

from django.contrib.staticfiles.testing import StaticLiveServerTestCase
from django.urls import reverse

from .helpers import creeaza_invitatie, creeaza_user

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover — CI îl instalează din requirements-dev.txt
    sync_playwright = None

ASTEAPTA_MS = 4000  # mai mult decât orice auto-dismiss vechi (toast-ul galeriei dispărea după 1,8–3 s)


@unittest.skipIf(sync_playwright is None, "playwright lipsește (pip install -r requirements-dev.txt)")
class MesajePubliceBrowserTest(StaticLiveServerTestCase):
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
        self.page = self.browser.new_page(viewport={"width": 390, "height": 844})  # telefon

    def tearDown(self):
        self.page.close()

    def _url(self, nume, slug):
        return self.live_server_url + reverse(nume, kwargs={"slug_or_id": slug})

    def _trimite_rsvp_invalid(self, slug):
        p = self.page
        p.goto(self._url("inv_publica", slug))
        csrf = p.eval_on_selector("input[name=csrfmiddlewaretoken]", "e => e.value")
        with p.expect_navigation():
            p.evaluate("""t => { const f = document.createElement('form'); f.method = 'post';
                for (const [k, v] of Object.entries({csrfmiddlewaretoken: t, raspuns: 'da', prenume: '', nume: ''})) {
                  const i = document.createElement('input'); i.name = k; i.value = v; f.appendChild(i); }
                document.body.appendChild(f); f.submit(); }""", csrf)

    def test_rsvp_mesajul_e_langa_formular_si_nu_dispare_singur(self):
        owner = creeaza_user("ana")
        for sablon in ("nunta_minimalist.html", "belvedere_nocturn.html"):
            inv = creeaza_invitatie(owner, slug=sablon.split(".")[0].replace("_", "-"), sablon=sablon, cu_poze=False)
            with self.subTest(sablon=sablon):
                self._trimite_rsvp_invalid(inv.link_personalizat)
                p = self.page
                langa = p.locator("#mesaje-formular .pub-mesaj").first
                sus = p.locator(".pub-mesaje--sus .pub-mesaj").first
                # copia principală stă în același container cu formularul RSVP
                self.assertTrue(p.evaluate("""() => { const m = document.getElementById('mesaje-formular');
                    return !!m && !!m.parentElement.querySelector('form.rsvp-wizard'); }"""))
                langa.scroll_into_view_if_needed()
                self.assertTrue(langa.is_visible())
                self.assertIn("Completează prenumele", langa.inner_text())
                self.assertEqual(langa.get_attribute("role"), "alert")
                self.assertEqual(p.locator(".pub-mesaje--sus").get_attribute("aria-hidden"), "true")
                p.wait_for_timeout(ASTEAPTA_MS)
                self.assertTrue(langa.is_visible())  # nu dispare singur
                total = p.locator(".pub-mesaj").count()  # 2 erori (prenume, nume) × 2 copii
                self.assertEqual(total, 4)
                langa.locator("[data-inchide-mesaj]").click()  # închide mesajul în ambele copii
                self.assertEqual(p.locator('.pub-mesaj[data-mesaj="1"]').count(), 0)
                self.assertEqual(p.locator(".pub-mesaj").count(), 2)  # celălalt mesaj rămâne
                self.assertEqual(sus.count(), 1)

    def _logheaza(self, user):
        """Sesiunea organizatorului (acces direct la galerie, fără poarta invitaților)."""
        self.client.force_login(user)
        cookie = self.client.cookies["sessionid"]
        self.page.context.add_cookies([{"name": "sessionid", "value": cookie.value, "url": self.live_server_url}])

    def test_galeria_mesajul_e_langa_formular_si_nu_dispare_singur(self):
        owner = creeaza_user("ana")
        inv = creeaza_invitatie(owner, slug="galerie-test", cu_poze=False, pachet="premium")
        self._logheaza(owner)
        p = self.page
        p.goto(self._url("galerie_publica", inv.link_personalizat))
        p.click("#tabGuestbook")
        p.fill("#gbNume", "Ion")
        p.fill("#gbMesaj", "Felicitări!")
        p.click("#gbSend")
        mesaj = p.locator("#gbForm .gp-mesaj")
        mesaj.wait_for(state="visible")
        self.assertIn("Mesaj trimis", mesaj.inner_text())
        self.assertEqual(mesaj.get_attribute("role"), "status")
        p.wait_for_timeout(ASTEAPTA_MS)
        self.assertTrue(mesaj.is_visible())  # înainte: toast care dispărea după 1,8 s
        mesaj.locator(".gp-mesaj__inchide").click()
        self.assertEqual(p.locator("#gbForm .gp-mesaj").count(), 0)

    def test_galeria_goala_nu_cere_media_in_bucla(self):
        """B90: la o galerie goală, page rămânea 0 și observatorul de scroll cerea page=1 la nesfârșit."""
        owner = creeaza_user("ana")
        inv = creeaza_invitatie(owner, slug="galerie-goala", cu_poze=False, pachet="premium")
        self._logheaza(owner)
        cereri = []
        self.page.on("request", lambda r: cereri.append(r.url) if "/media/" in r.url else None)
        self.page.goto(self._url("galerie_publica", inv.link_personalizat))
        self.page.wait_for_timeout(2500)
        self.assertLessEqual(len(cereri), 1, cereri)

    def test_invitatul_anonim_primeste_raspuns_json_la_acces(self):
        """B89: fără cookie CSRF, verificarea accesului dădea 403 HTML, afișat ca „Unexpected token '<'”."""
        inv = creeaza_invitatie(creeaza_user("ana"), slug="galerie-anonim", cu_poze=False, pachet="premium")
        raspunsuri = []
        self.page.on("response", lambda r: raspunsuri.append(r.status) if "/acces/" in r.url else None)
        self.page.goto(self._url("galerie_publica", inv.link_personalizat))
        self.page.wait_for_timeout(1500)
        self.assertEqual(raspunsuri, [200])
        self.assertNotIn("Unexpected token", self.page.inner_text("#gateMsg"))
