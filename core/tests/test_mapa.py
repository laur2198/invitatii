"""
`genereaza_mapa` rulează fără erori, fără bază de date, cu output determinist,
și păstrează secțiunea „Note” scrisă de mână.
"""
import tempfile
from io import StringIO
from pathlib import Path

from django.core.management import call_command
from django.test import SimpleTestCase

from core.services.mapa.randare import MARCAJ_NOTE


class GenereazaMapaTest(SimpleTestCase):
    def _genereaza(self, cale):
        call_command("genereaza_mapa", output=str(cale), stdout=StringIO())
        return cale.read_text(encoding="utf-8")

    def test_ruleaza_si_contine_sectiunile(self):
        with tempfile.TemporaryDirectory() as tmp:
            text = self._genereaza(Path(tmp) / "MAPA.md")
        for sectiune in ("## Cuprins", "## Rute pe funcționalități", "## Template-uri",
                         "## Modele și relații", "## ⚠️ Avertismente", MARCAJ_NOTE):
            self.assertIn(sectiune, text)
        self.assertIn("`/buget/`", text)
        self.assertIn("core/views/buget/sumar.py:", text)
        self.assertIn("`Purchase`", text)

    def test_cbv_cu_template_din_as_view_nu_e_fals_pozitiv(self):
        with tempfile.TemporaryDirectory() as tmp:
            text = self._genereaza(Path(tmp) / "MAPA.md")
        self.assertIn("`auth/password_reset.html`", text)
        self.assertNotIn("registration/password_reset_form.html", text)

    def test_determinist_si_pastreaza_notele(self):
        with tempfile.TemporaryDirectory() as tmp:
            cale = Path(tmp) / "MAPA.md"
            prima = self._genereaza(cale)
            cale.write_text(prima.replace(
                MARCAJ_NOTE, MARCAJ_NOTE + "\n\nNotă de test scrisă de mână.\n", 1,
            ), encoding="utf-8")
            a_doua = self._genereaza(cale)
        self.assertIn("Notă de test scrisă de mână.", a_doua)
        self.assertEqual(prima.split(MARCAJ_NOTE)[0], a_doua.split(MARCAJ_NOTE)[0])
