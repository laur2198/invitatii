"""B12: drepturile pe pachete, aplicate în cod — matrice pachet × funcție, limite, publicare, invitații noi.

Principiul: folosirea e gratuită, rezultatul e plătit. Drepturile țin de invitație (inclusiv pentru colaboratori).
"""
from unittest import mock

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from core.models import BudgetCategory, EventCollaborator, GalleryMedia, Invitatie, Notificare, Raspunsuri, Templates
from core.notificari import TITLU_LIMITA_INVITATI
from core.services import pachete
from core.services.rsvp import _process_rsvp_submission

from .helpers import creeaza_invitatie, creeaza_user, cumpara_pachet, fara_loguri
from .test_verificare_email import _verifica

PACHETE = (None, "esential", "complet", "premium")
SLUG = "ana-si-mihai"


def _url(nume, inv):
    """Rutele protejate; `?inv=` alege invitația acolo unde view-ul o ia din sesiune / query."""
    q = f"?inv={inv.pk}"
    rute = {
        "buget_csv": reverse("budget_export_summary") + q,
        "buget_pdf": reverse("budget_export_pdf") + q,
        "mese_pdf": reverse("mese_export_pdf") + q,
        "desfasurator_pdf": reverse("timeline_export_pdf") + q,
        "rsvp_csv": reverse("raspunsurile_mele") + q + "&export=csv",
        "galerie_organizator": reverse("galerie_foto") + q,
        "galerie_qr": reverse("galerie_qr", kwargs={"pk": inv.pk}),
        "galerie_statistici": reverse("galerie_statistici", kwargs={"pk": inv.pk}),
        "galerie_zip": reverse("galerie_download_zip", kwargs={"pk": inv.pk}),
        "guestbook_print": reverse("galerie_guestbook_print", kwargs={"pk": inv.pk}),
    }
    return rute[nume]


EXPORTURI = ("buget_csv", "buget_pdf", "mese_pdf", "desfasurator_pdf", "rsvp_csv")
GALERIE = ("galerie_organizator", "galerie_qr", "galerie_statistici", "galerie_zip", "guestbook_print")


class DrepturiTest(TestCase):
    def setUp(self):
        self.owner = creeaza_user("ana")

    def _inv(self, pachet, slug=SLUG):
        return creeaza_invitatie(self.owner, slug=slug, cu_poze=False, pachet=pachet)

    def test_functiile_fiecarui_pachet(self):
        asteptat = {
            None: set(),
            "esential": {"publicare"},
            "complet": {"publicare", "colaboratori", "exporturi"},
            "premium": {"publicare", "colaboratori", "exporturi", "sabloane_premium", "fara_branding", "galerie"},
        }
        for i, pachet in enumerate(PACHETE):
            with self.subTest(pachet=pachet):
                self.assertEqual(set(pachete.drepturi(self._inv(pachet, slug=f"i{i}")).functii), asteptat[pachet])

    def test_add_on_galerie_si_pachetul_cel_mai_mare_castiga(self):
        inv = self._inv("esential")
        cumpara_pachet(inv, "galerie")
        d = pachete.drepturi(inv)
        self.assertTrue(d.are(pachete.GALERIE))
        self.assertEqual((d.pachet, d.max_galerie_mb), ("esential", 51200))
        cumpara_pachet(inv, "complet")  # upgrade
        self.assertEqual(pachete.drepturi(inv).pachet, "complet")
        self.assertTrue(pachete.drepturi(inv).are(pachete.EXPORTURI))

    def test_plata_neconfirmata_sau_rambursata_nu_da_drepturi(self):
        inv = self._inv(None)
        for status in ("pending", "failed", "refunded"):
            p = cumpara_pachet(inv, "premium")
            p.status = status
            p.save()
        self.assertEqual(pachete.drepturi(inv).pachet, pachete.GRATUIT)

    def test_acelasi_plafon_de_invitati_pentru_toate_pachetele(self):
        """Decizie 2026-11-16: pachetele diferă prin funcții, nu prin numărul de invitați."""
        self.assertEqual(pachete.MAX_INVITATI, 1000)
        self.assertFalse(hasattr(pachete.drepturi(self._inv("premium")), "max_invitati"))
        for i, pachet in enumerate(PACHETE):
            inv = self._inv(pachet, slug=f"p{i}")
            Raspunsuri.objects.create(invitatie=inv, confirmare=True, raspuns="da", nume="A", prenume="B",
                                      numar_persoane=1000)
            with self.subTest(pachet=pachet):
                self.assertFalse(pachete.peste_plafon_invitati(inv))
                self.assertTrue(pachete.peste_plafon_invitati(inv, in_plus=1))


class RutePeStatutTest(TestCase):
    """Matrice: fiecare export / pagină de galerie, pe fiecare pachet → permis sau 402."""

    def setUp(self):
        self.owner = creeaza_user("ana")
        self.client.force_login(self.owner)

    def test_exporturi_doar_complet_si_premium(self):
        for i, pachet in enumerate(PACHETE):
            inv = creeaza_invitatie(self.owner, slug=f"e{i}", cu_poze=False, pachet=pachet)
            BudgetCategory.objects.create(event=inv, name="Sală", order=1)
            for ruta in EXPORTURI:
                with self.subTest(pachet=pachet, ruta=ruta), fara_loguri():
                    cod = self.client.get(_url(ruta, inv)).status_code
                    if pachet in ("complet", "premium"):
                        self.assertEqual(cod, 200)
                    else:
                        self.assertEqual(cod, 402)

    def test_exportul_unei_categorii_de_buget(self):
        for pachet, cod in ((None, 402), ("complet", 200)):
            inv = creeaza_invitatie(self.owner, slug=f"c{pachet}", cu_poze=False, pachet=pachet)
            cat = BudgetCategory.objects.create(event=inv, name="Sală", order=1)
            with self.subTest(pachet=pachet):
                r = self.client.get(reverse("budget_export_category", kwargs={"category_id": cat.id}))
                self.assertEqual(r.status_code, cod)

    def test_galeria_doar_premium_sau_add_on(self):
        cazuri = [(None, 402), ("esential", 402), ("complet", 402), ("premium", 200)]
        for i, (pachet, cod) in enumerate(cazuri + [("galerie", 200)]):
            slug_plan = "complet" if pachet == "galerie" else pachet
            inv = creeaza_invitatie(self.owner, slug=f"g{i}", cu_poze=False, pachet=slug_plan)
            if pachet == "galerie":
                cumpara_pachet(inv, "galerie")
            for ruta in GALERIE:
                with self.subTest(pachet=pachet, ruta=ruta), fara_loguri():
                    r = self.client.get(_url(ruta, inv))
                    if cod == 200:
                        self.assertNotEqual(r.status_code, 402)
                        self.assertLess(r.status_code, 500)
                    else:
                        self.assertEqual(r.status_code, 402)

    def test_organizarea_ramane_gratuita(self):
        inv = creeaza_invitatie(self.owner, slug="gratuit", cu_poze=False, pachet=None)
        q = f"?inv={inv.pk}"
        for ruta in ("budget_summary", "checklist", "organizare_mese", "raspunsurile_mele", "grupuri_dashboard",
                     "timeline", "colaboratori"):
            with self.subTest(ruta=ruta):
                self.assertEqual(self.client.get(reverse(ruta) + q).status_code, 200)

    def test_pagina_de_pachet_necesar_si_json(self):
        inv = creeaza_invitatie(self.owner, slug="x", cu_poze=False, pachet=None)
        r = self.client.get(_url("buget_pdf", inv))
        self.assertContains(r, "Complet", status_code=402)
        self.assertContains(r, f"?inv={inv.pk}", status_code=402)
        r = self.client.get(_url("galerie_qr", inv), HTTP_ACCEPT="application/json")
        self.assertEqual((r.status_code, r.json()["pachet_necesar"]), (402, "galerie"))

    def test_exportul_gdpr_e_gratuit(self):
        creeaza_invitatie(self.owner, slug="x", cu_poze=False, pachet=None)
        self.assertEqual(self.client.get(reverse("cont_export_date")).status_code, 200)

    def test_colaboratorul_are_drepturile_invitatiei(self):
        inv = creeaza_invitatie(self.owner, slug="x", cu_poze=False, pachet="complet")
        nas = creeaza_user("nas")
        EventCollaborator.objects.create(invitation=inv, user=nas, email=nas.email, accepted=True,
                                         role=EventCollaborator.ROLE_ADMIN)
        BudgetCategory.objects.create(event=inv, name="Sală", order=1)
        self.client.force_login(nas)
        self.assertEqual(self.client.get(_url("buget_csv", inv)).status_code, 200)


class ColaboratoriTest(TestCase):
    def setUp(self):
        self.owner = creeaza_user("ana")
        self.client.force_login(self.owner)

    def _invita(self, inv):
        return self.client.post(reverse("colaborator_invita"), {"inv": str(inv.pk), "email": "nas@exemplu.ro",
                                                                 "role": EventCollaborator.ROLE_NAS})

    def test_gratuit_si_esential_nu_pot_invita(self):
        for pachet in (None, "esential"):
            inv = creeaza_invitatie(self.owner, slug=f"i{pachet}", cu_poze=False, pachet=pachet)
            with self.subTest(pachet=pachet):
                self._invita(inv)
                self.assertFalse(EventCollaborator.objects.filter(invitation=inv).exists())

    def test_complet_poate_invita(self):
        inv = creeaza_invitatie(self.owner, cu_poze=False, pachet="complet")
        with self.captureOnCommitCallbacks(execute=True):
            self._invita(inv)
        self.assertTrue(EventCollaborator.objects.filter(invitation=inv, email="nas@exemplu.ro").exists())


class PublicareTest(TestCase):
    def setUp(self):
        self.owner = creeaza_user("ana")
        _verifica(self.owner)
        self.client.force_login(self.owner)

    def _publica(self, inv):
        self.client.post(reverse("invitatie_publicare", kwargs={"pk": inv.pk}))
        inv.refresh_from_db()
        return inv.e_publicata

    def test_gratuitul_nu_poate_publica_esentialul_da(self):
        gratuit = creeaza_invitatie(self.owner, slug="g", cu_poze=False, publicata=False, pachet=None)
        self.assertFalse(self._publica(gratuit))
        esential = creeaza_invitatie(self.owner, slug="e", cu_poze=False, publicata=False, pachet="esential")
        self.assertTrue(self._publica(esential))

    def test_sablonul_premium_cere_premium_la_publicare(self):
        Templates.objects.create(titlu="Lux", alias="lux", categorie="nunta", template_url="lux.html", premium=True)
        inv = creeaza_invitatie(self.owner, cu_poze=False, publicata=False, pachet="complet", sablon="lux.html")
        self.assertIn("premium", " ".join(pachete.motive_publicare(inv)))
        self.assertFalse(self._publica(inv))
        cumpara_pachet(inv, "premium")
        self.assertTrue(self._publica(inv))

    def test_niciun_sablon_nu_e_premium_acum(self):
        self.assertFalse(Templates.objects.filter(premium=True).exists())

    def test_branding_ascuns_doar_pe_premium(self):
        for pachet, afisat in (("complet", True), ("premium", False)):
            inv = creeaza_invitatie(self.owner, slug=f"b{pachet}", cu_poze=False, pachet=pachet)
            with self.subTest(pachet=pachet):
                r = self.client.get(reverse("inv_publica", kwargs={"slug_or_id": inv.link_personalizat}))
                self.assertEqual(r.context["afiseaza_branding"], afisat)


class GaleriePublicaFaraPachetTest(TestCase):
    def test_galeria_unei_invitatii_publicate_fara_galerie_nu_exista(self):
        creeaza_invitatie(creeaza_user("ana"), slug=SLUG, cu_poze=False, pachet="complet")
        for nume in ("galerie_publica", "galerie_publica_media_api", "galerie_guestbook"):
            with self.subTest(ruta=nume):
                self.assertEqual(self.client.get(reverse(nume, kwargs={"slug_or_id": SLUG})).status_code, 404)
        self.assertEqual(self.client.get(reverse("inv_publica", kwargs={"slug_or_id": SLUG})).status_code, 200)


class LimiteTest(TestCase):
    def setUp(self):
        self.owner = creeaza_user("ana")

    def _rsvp(self, inv, persoane):
        from django.contrib.messages.storage.fallback import FallbackStorage
        from django.contrib.sessions.backends.db import SessionStore
        from django.test import RequestFactory
        request = RequestFactory().post("/", {"raspuns": "da", "prenume": "Ion", "nume": "Pop",
                                              "numar_persoane": str(persoane)})
        request.session = SessionStore()
        request._messages = FallbackStorage(request)
        from django.contrib.auth.models import AnonymousUser
        request.user = AnonymousUser()
        return _process_rsvp_submission(request, inv, "inv_publica", {"slug_or_id": inv.link_personalizat})

    def test_rsvp_peste_plafon_e_salvat_si_organizatorul_anuntat_o_data(self):
        inv = creeaza_invitatie(self.owner, cu_poze=False, pachet="esential")
        Raspunsuri.objects.create(invitatie=inv, confirmare=True, raspuns="da", nume="A", prenume="B",
                                  numar_persoane=999)
        self._rsvp(inv, 2)  # 1001 → peste plafon
        self._rsvp(inv, 3)
        self.assertEqual(Raspunsuri.objects.filter(invitatie=inv).count(), 3)  # invitatul nu e refuzat
        self.assertEqual(Notificare.objects.filter(invitation=inv, titlu=TITLU_LIMITA_INVITATI).count(), 1)

    def test_rsvp_fara_galerie_nu_da_token_de_galerie(self):
        from core.models import GalleryAccessToken
        inv = creeaza_invitatie(self.owner, cu_poze=False, pachet="esential")
        self._rsvp(inv, 1)
        self.assertFalse(GalleryAccessToken.objects.filter(invitation=inv).exists())
        premium = creeaza_invitatie(self.owner, slug="p", cu_poze=False, pachet="premium")
        self._rsvp(premium, 1)
        self.assertTrue(GalleryAccessToken.objects.filter(invitation=premium).exists())

    def test_esentialul_nu_mai_are_limita_de_100(self):
        inv = creeaza_invitatie(self.owner, cu_poze=False, pachet="esential")
        Raspunsuri.objects.create(invitatie=inv, confirmare=True, raspuns="da", nume="A", prenume="B",
                                  numar_persoane=500)
        self._rsvp(inv, 2)
        self.assertFalse(Notificare.objects.filter(invitation=inv, titlu=TITLU_LIMITA_INVITATI).exists())

    def test_adaugarea_manuala_peste_plafon_e_refuzata(self):
        inv = creeaza_invitatie(self.owner, cu_poze=False, pachet=None)  # și pe gratuit, același plafon
        Raspunsuri.objects.create(invitatie=inv, confirmare=True, raspuns="da", nume="A", prenume="B",
                                  numar_persoane=999)
        self.client.force_login(self.owner)
        date = {"invitatie_id": str(inv.pk), "nume": "Pop", "prenume": "Ion", "raspuns": "da"}
        self.client.post(reverse("raspunsurile_mele"), {**date, "numar_persoane": "2"})
        self.assertEqual(Raspunsuri.objects.filter(invitatie=inv).count(), 1)
        self.client.post(reverse("raspunsurile_mele"), {**date, "numar_persoane": "1"})  # exact 1000: ok
        self.client.post(reverse("raspunsurile_mele"), {**date, "raspuns": "nu"})  # refuzurile nu contează
        self.assertEqual(Raspunsuri.objects.filter(invitatie=inv).count(), 3)

    def test_limita_de_fisiere_e_doar_anti_abuz(self):
        """B84: 10.000 de fișiere pe invitație (cu originale de ~5 MB, cam cât încap în 50 GB)."""
        from django.conf import settings

        from core.services import galerie_upload
        self.assertEqual(settings.GALLERY_MAX_MEDIA_PER_INVITATION, 10000)
        self.assertEqual(galerie_upload.GALLERY_MAX_MEDIA_PER_INVITATION, 10000)

    def test_spatiul_galeriei(self):
        """Limita reală e 50 GB; în test 1 MB (GalleryMedia.size e int pe 32 de biți — un fișier ≤ 25 MB)."""
        inv = creeaza_invitatie(self.owner, cu_poze=False, pachet="premium")
        GalleryMedia.objects.create(invitation=inv, owner=self.owner, file="g/a.jpg", size=1024 * 1024 - 10)
        self.client.force_login(self.owner)
        url = reverse("galerie_publica_upload_api", kwargs={"slug_or_id": inv.link_personalizat})
        with mock.patch.object(pachete, "GALERIE_MB", 1):
            r = self.client.post(url, {"files": SimpleUploadedFile("a.jpg", b"x" * 100, content_type="image/jpeg")})
        self.assertEqual(r.status_code, 400)
        self.assertIn("spațiul inclus", r.json()["error"])
        self.assertEqual(pachete.drepturi(inv).max_galerie_mb, 51200)  # 50 GB


class InvitatiiNoiTest(TestCase):
    """B29: cel mult o invitație fără pachet per cont; ștergerea + recrearea nu mai aduce nimic gratuit."""

    def setUp(self):
        self.owner = creeaza_user("ana")

    def test_a_doua_invitatie_fara_pachet_e_refuzata(self):
        inv = creeaza_invitatie(self.owner, cu_poze=False, pachet=None)
        self.assertFalse(pachete.poate_crea_invitatie(self.owner)[0])
        cumpara_pachet(inv, "esential")
        self.assertTrue(pachete.poate_crea_invitatie(self.owner)[0])

    def test_stergerea_elibereaza_locul_gratuit(self):
        inv = creeaza_invitatie(self.owner, cu_poze=False, pachet=None)
        inv.soft_delete()
        self.assertTrue(pachete.poate_crea_invitatie(self.owner)[0])
        self.assertEqual(Invitatie.all_objects.filter(owner=self.owner).count(), 1)

    def test_pagina_de_creare_trimite_la_preturi(self):
        creeaza_invitatie(self.owner, cu_poze=False, pachet=None)
        self.client.force_login(self.owner)
        self.assertRedirects(self.client.get(reverse("creare_invitatie")), reverse("preturi"),
                             fetch_redirect_response=False)
