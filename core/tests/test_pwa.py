"""PWA: manifestul, iconițele, service worker-ul (doar /static/ în cache — niciodată pagini sau API)."""
import json
import re

from django.contrib.staticfiles import finders
from django.test import TestCase
from django.urls import reverse
from PIL import Image

from .browser import BrowserTestCase
from .helpers import creeaza_invitatie, creeaza_user


class ManifestTest(TestCase):
    def setUp(self):
        with open(finders.find("manifest.json"), encoding="utf-8") as fisier:
            self.manifest = json.load(fisier)

    def test_campurile_de_baza(self):
        m = self.manifest
        self.assertEqual((m["lang"], m["display"], m["scope"]), ("ro", "standalone", "/"))
        self.assertTrue(m["start_url"].startswith("/dashboard/"))
        self.assertNotIn("botez", m["description"])  # botezul/aniversarea sunt ascunse la lansare

    def test_iconitele_exista_si_au_marimea_declarata(self):
        scopuri = set()
        for icon in self.manifest["icons"]:
            cale = finders.find(icon["src"].removeprefix("/static/"))
            with self.subTest(icon=icon["src"]):
                self.assertIsNotNone(cale)
                if icon["type"] == "image/png":
                    latura = int(icon["sizes"].split("x")[0])
                    self.assertEqual(Image.open(cale).size, (latura, latura))
            scopuri.add(icon["purpose"])
        self.assertIn("maskable", scopuri)
        self.assertTrue({"192x192", "512x512"} <= {i["sizes"] for i in self.manifest["icons"]})


class ServiceWorkerTest(TestCase):
    def test_servit_de_la_radacina(self):
        r = self.client.get(reverse("service_worker"))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(reverse("service_worker"), "/sw.js")
        self.assertTrue(r["Content-Type"].startswith("application/javascript"))
        self.assertEqual(r["Service-Worker-Allowed"], "/")
        self.assertEqual(r["Cache-Control"], "no-cache")

    def test_cacheaza_doar_static(self):
        cod = self.client.get(reverse("service_worker")).content.decode()
        caile = set(re.findall(r"""['"](/[a-z\-]+/)""", cod))
        self.assertEqual(caile, {"/static/"})  # nicio altă rută (/inv/, /galerie-publica/, /api/, /media/…)

    def test_paginile_inregistreaza_worker_ul(self):
        user = creeaza_user("ana")
        creeaza_invitatie(user, cu_poze=False)
        self.client.force_login(user)
        for url in (reverse("home"), reverse("dashboard")):
            with self.subTest(url=url):
                self.assertContains(self.client.get(url), "pwa/inregistrare")


class ServiceWorkerBrowserTest(BrowserTestCase):
    """În Chromium: după ce worker-ul e activ, prin cache trec doar fișierele din /static/."""

    def test_in_cache_ajung_doar_staticele(self):
        user = creeaza_user("ana")
        inv = creeaza_invitatie(user, cu_poze=False)
        self._logheaza(user)
        p = self.page
        p.goto(self.live_server_url + reverse("dashboard"))
        p.evaluate("() => navigator.serviceWorker.ready")
        for cale in (reverse("dashboard"), reverse("raspunsurile_mele"), f"/inv/{inv.link_personalizat}/",
                     reverse("organizare_mese_api") + f"?inv={inv.pk}"):
            p.goto(self.live_server_url + cale)  # a doua vizită: worker-ul controlează pagina
        cache = p.evaluate("""async () => {
            const urls = [];
            for (const nume of await caches.keys()) {
              const c = await caches.open(nume);
              for (const r of await c.keys()) urls.push(new URL(r.url).pathname);
            }
            return urls; }""")
        self.assertTrue(cache, "worker-ul n-a cacheat nimic — nu e activ?")
        self.assertEqual([u for u in cache if not u.startswith("/static/")], [])
