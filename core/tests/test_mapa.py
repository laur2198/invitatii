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


class ReferinteSabloaneTest(SimpleTestCase):
    """Un template e referit doar din context de randare și doar din cod la care ajunge ceva."""

    COD = '''
from django.shortcuts import render
from core.emails import _send

def mort():
    return _send(template="emails/mort.html")

def recursiv():
    recursiv()
    return render(None, "recursiv.html")

def viu(request):
    return render(request, "viu.html")

def apelant(request):
    return viu(request)

@register.simple_tag
def tag():
    return render_to_string("tag.html")

SIR_OARECARE = "doar_un_sir.html"

class Pagina:
    template_name = "cbv.html"
'''

    def test_reguli(self):
        from core.services.mapa.sabloane import _referinte_python
        with tempfile.TemporaryDirectory() as radacina:
            (Path(radacina) / "core").mkdir()
            (Path(radacina) / "core" / "modul.py").write_text(self.COD, encoding="utf-8")
            toate, vii = _referinte_python(radacina)
        self.assertEqual(set(toate), {"emails/mort.html", "recursiv.html", "viu.html", "tag.html", "cbv.html"})
        self.assertEqual(set(vii), {"viu.html", "tag.html", "cbv.html"})

    def test_sabloanele_de_email_nefolosite_apar_nereferite(self):
        """M12 (decizia S2): raportul post-eveniment nu are încă apelant (se conectează în S7) → nereferit;
        emailurile conectate în S2 și cele folosite deja rămân referite."""
        from django.conf import settings

        from core.services.mapa.sabloane import construieste_harta
        nereferite = set(construieste_harta(settings.BASE_DIR).nereferite)
        self.assertIn("emails/raport_post_eveniment.html", nereferite)
        self.assertFalse({"emails/welcome.html", "emails/rsvp_notification.html", "emails/payment_receipt.html",
                          "emails/collaborator_invite.html", "emails/ecard_broadcast.html",
                          "emails/account_deleted.html", "emails/dar_receipt.html"} & nereferite)


class ServiciiPrinModulTest(SimpleTestCase):
    """Apelurile `modul.functie` (ex. `from core.services import csv_sigur` + `csv_sigur.writer(...)`) apar
    în coloana Servicii, ca cele importate direct."""

    def test_csv_sigur_writer_in_coloana_servicii(self):
        from django.conf import settings

        from core.services.mapa.analiza_cod import analizeaza_view
        from core.views.buget.export import budget_export_summary
        info = analizeaza_view(budget_export_summary, settings.BASE_DIR)
        self.assertIn("services.csv_sigur.writer", info.servicii)
        self.assertIn("services.acces._get_selected_event", info.servicii)  # importurile directe rămân
