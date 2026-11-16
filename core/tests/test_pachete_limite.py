"""B12: limitele care nu sunt funcții de pachet — plafonul de invitați, spațiul și fișierele galeriei,
invitațiile noi fără pachet (B29). Mutat din test_pachete.py (limita de 300 de linii)."""
from unittest import mock

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from core.models import GalleryMedia, Invitatie, Notificare, Raspunsuri
from core.notificari import TITLU_LIMITA_INVITATI
from core.services import pachete
from core.services.rsvp import _process_rsvp_submission

from .helpers import creeaza_invitatie, creeaza_user, cumpara_pachet


class LimiteTest(TestCase):
    def setUp(self):
        self.owner = creeaza_user("ana")

    def _rsvp(self, inv, persoane, raspuns="da"):
        from django.contrib.auth.models import AnonymousUser
        from django.contrib.messages.storage.fallback import FallbackStorage
        from django.contrib.sessions.backends.db import SessionStore
        from django.test import RequestFactory
        request = RequestFactory().post("/", {"raspuns": raspuns, "prenume": "Ion", "nume": "Pop",
                                              "numar_persoane": str(persoane)})
        request.session = SessionStore()
        request._messages = FallbackStorage(request)
        request.user = AnonymousUser()
        self.ultimul_request = request
        return _process_rsvp_submission(request, inv, "inv_publica", {"slug_or_id": inv.link_personalizat})

    def _mesaje(self):
        return [str(m) for m in self.ultimul_request._messages]

    def test_rsvp_peste_plafon_e_refuzat_si_organizatorul_anuntat_o_data(self):
        """Decizie 2026-11-16: plafonul anti-abuz e strict și la RSVP."""
        from core.services.rsvp import MESAJ_LISTA_COMPLETA
        inv = creeaza_invitatie(self.owner, cu_poze=False, pachet="esential")
        Raspunsuri.objects.create(invitatie=inv, confirmare=True, raspuns="da", nume="A", prenume="B",
                                  numar_persoane=999)
        self.assertIsNone(self._rsvp(inv, 2))  # 1001 → refuzat
        self.assertEqual(self._mesaje(), [MESAJ_LISTA_COMPLETA])
        self._rsvp(inv, 3)
        self.assertEqual(Raspunsuri.objects.filter(invitatie=inv).count(), 1)
        self.assertEqual(Notificare.objects.filter(invitation=inv, titlu=TITLU_LIMITA_INVITATI).count(), 1)

    def test_exact_la_plafon_trece_refuzul_si_poate_raman_neafectate(self):
        inv = creeaza_invitatie(self.owner, cu_poze=False, pachet="esential")
        Raspunsuri.objects.create(invitatie=inv, confirmare=True, raspuns="da", nume="A", prenume="B",
                                  numar_persoane=999)
        self.assertIsNotNone(self._rsvp(inv, 1))  # exact 1000: acceptat
        self.assertIsNotNone(self._rsvp(inv, 2, raspuns="nu"))
        self.assertIsNotNone(self._rsvp(inv, 2, raspuns="poate"))
        self.assertEqual(Raspunsuri.objects.filter(invitatie=inv).count(), 4)
        self.assertFalse(Notificare.objects.filter(invitation=inv, titlu=TITLU_LIMITA_INVITATI).exists())

    def test_pagina_publica_arata_mesajul_prietenos(self):
        inv = creeaza_invitatie(self.owner, cu_poze=False, pachet="esential")
        Raspunsuri.objects.create(invitatie=inv, confirmare=True, raspuns="da", nume="A", prenume="B",
                                  numar_persoane=1000)
        url = reverse("inv_publica", kwargs={"slug_or_id": inv.link_personalizat})
        r = self.client.post(url, {"raspuns": "da", "prenume": "Ion", "nume": "Pop", "numar_persoane": "1"},
                             follow=True)
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Lista de confirmări a acestei invitații e completă. Contactați direct mirii.")
        self.assertEqual(Raspunsuri.objects.filter(invitatie=inv).count(), 1)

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
