"""_process_rsvp_submission: interpretarea răspunsului și accesul la galerie (token în sesiune)."""
from unittest import mock

from django.contrib.messages import get_messages
from django.contrib.messages.storage.fallback import FallbackStorage
from django.contrib.sessions.backends.db import SessionStore
from django.test import RequestFactory, TestCase

from core.models import GalleryAccessToken, Raspunsuri
from core.services.galerie_acces import _gallery_session_key
from core.services.rsvp import _parse_confirmare, _parse_positive_int, _process_rsvp_submission

from .helpers import creeaza_invitatie, creeaza_user


class InterpretareTest(TestCase):
    def test_parse_confirmare(self):
        for valoare, asteptat in (("da", True), ("TRUE", True), ("1", True), ("nu", False), ("off", False),
                                  (True, True), (None, "implicit"), ("", "implicit"), ("poate", "implicit")):
            with self.subTest(valoare=valoare):
                self.assertEqual(_parse_confirmare(valoare, default="implicit"), asteptat)

    def test_parse_positive_int(self):
        self.assertEqual([_parse_positive_int(v) for v in ("3", "0", "-2", "abc", None)], [3, 1, 1, 1, 1])
        self.assertEqual(_parse_positive_int("0", default=5, strict=True), 5)


class ProcesareRsvpTest(TestCase):
    def setUp(self):
        self.inv = creeaza_invitatie(creeaza_user("ana"), cu_poze=False)
        self.sesiune = SessionStore()

    def _cerere(self, date):
        request = RequestFactory().post("/", date)
        request.session = self.sesiune
        request._messages = FallbackStorage(request)
        return request

    def _proceseaza(self, **date):
        self.request = self._cerere({"prenume": "Ion", "nume": "Pop", **date})
        return _process_rsvp_submission(self.request, self.inv, "inv_publica", {"slug_or_id": "x"})

    def _mesaje(self):
        return [str(m) for m in get_messages(self.request)]

    def test_get_nu_face_nimic(self):
        request = RequestFactory().get("/")
        self.assertIsNone(_process_rsvp_submission(request, self.inv, "inv_publica"))

    def test_campul_vechi_confirmare_e_acceptat(self):
        self._proceseaza(confirmare="true")
        self._proceseaza(confirmare="false", prenume="Maria")
        self.assertEqual(sorted(Raspunsuri.objects.values_list("prenume", "raspuns", "confirmare")),
                         [("Ion", "da", True), ("Maria", "nu", False)])

    def test_da_acorda_acces_la_galerie_fara_upload(self):
        raspuns = self._proceseaza(raspuns="da")
        self.assertEqual(raspuns.status_code, 302)
        token = GalleryAccessToken.objects.get(invitation=self.inv)
        self.assertEqual((token.status, token.allow_upload), (GalleryAccessToken.STATUS_ALLOWED, False))
        self.assertEqual(self.sesiune[_gallery_session_key(self.inv.id)], token.token)

    def test_nu_retrage_accesul_din_sesiune(self):
        self._proceseaza(raspuns="da")
        token = GalleryAccessToken.objects.get(invitation=self.inv)
        self._proceseaza(raspuns="nu")
        token.refresh_from_db()
        self.assertEqual((token.status, token.allow_upload), (GalleryAccessToken.STATUS_RSVP_NO, False))
        self.assertNotIn(_gallery_session_key(self.inv.id), self.sesiune)

    def test_date_invalide_intorc_none_si_nu_salveaza(self):
        self.assertIsNone(self._proceseaza(raspuns="", prenume=""))
        self.assertFalse(Raspunsuri.objects.exists())

    def test_mesajele_de_eroare(self):
        self._proceseaza(raspuns="", prenume=" ", nume="")
        self.assertEqual(self._mesaje(), ["Alege dacă poți veni.", "Completează prenumele.", "Completează numele."])

    def test_campurile_sunt_curatate_si_numarul_validat(self):
        self._proceseaza(raspuns="POATE", prenume="  Ion ", email=" i@x.ro ", numar_persoane="-3",
                         meniu=" vegetarian ", alergii=" nuci ", mesaj=" Vin! ")
        r = Raspunsuri.objects.get()
        self.assertEqual((r.raspuns, r.confirmare, r.prenume, r.email, r.numar_persoane, r.meniu, r.alergii, r.mesaj),
                         ("poate", False, "Ion", "i@x.ro", 1, "vegetarian", "nuci", "Vin!"))
        self.assertEqual(self._mesaje(), ["Multumim! Ti-am inregistrat raspunsul."])

    def test_notificarea_esuata_nu_blocheaza_rsvp(self):
        with mock.patch("core.services.rsvp.notifica_rsvp_nou", side_effect=RuntimeError), \
                self.assertLogs("core.services.rsvp", "ERROR"):
            raspuns = self._proceseaza(raspuns="da")
        self.assertEqual(raspuns.status_code, 302)
        self.assertEqual(Raspunsuri.objects.count(), 1)

    def test_nu_cu_token_strain_in_sesiune(self):
        """Un token al altui răspuns, aflat în sesiune, e retras și el la „nu”."""
        strain = GalleryAccessToken.objects.create(invitation=self.inv, token="tok-vechi", allow_upload=True)
        self.sesiune[_gallery_session_key(self.inv.id)] = "tok-vechi"
        self._proceseaza(raspuns="nu")
        strain.refresh_from_db()
        self.assertEqual((strain.status, strain.allow_upload), (GalleryAccessToken.STATUS_RSVP_NO, False))
