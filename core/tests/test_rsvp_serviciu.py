"""_process_rsvp_submission: interpretarea răspunsului și accesul la galerie (token în sesiune)."""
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
        return _process_rsvp_submission(self._cerere({"prenume": "Ion", "nume": "Pop", **date}),
                                        self.inv, "inv_publica", {"slug_or_id": "x"})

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
