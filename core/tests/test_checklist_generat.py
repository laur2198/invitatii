"""Checklist-ul pe luni generat automat (onboarding + sugestii) și recalcularea la schimbarea datei."""
from datetime import date, timedelta

from django.test import TestCase
from django.urls import reverse

from core.models import ChecklistTask, Invitatie
from core.services import checklist
from core.services.checklist_sarcini import SARCINI

from .helpers import creeaza_user

AZI = date(2026, 11, 16)


class ListaTest(TestCase):
    def test_forma_listei(self):
        titluri = [t for _, _, t, _ in checklist.sarcini()]
        self.assertTrue(all(len(s) in (3, 4) for s in SARCINI))
        self.assertGreaterEqual(len(SARCINI), 25)
        self.assertEqual(len(titluri), len(set(titluri)))  # titlul e cheia de idempotență
        for luni, zile, titlu, _ in checklist.sarcini():
            self.assertTrue(0 <= luni <= 12 and -60 <= zile <= 31 and titlu.strip() and len(titlu) <= 300)

    def test_corecturile_starii_civile_si_ale_bisericii(self):
        """Aprobate de Laurențiu: dosarul la 14 zile (certificatul valabil 14 zile), programarea civilă la 6 luni,
        publicarea la 3 luni, termenul RSVP la 1 lună și 2 săptămâni."""
        dupa_titlu = {t: (luni, zile, detalii) for luni, zile, t, detalii in checklist.sarcini()}
        dosar = dupa_titlu["Analizele prenupțiale și depunerea dosarului la Starea Civilă"]
        self.assertEqual(dosar[:2], (0, 14))
        self.assertIn("valabil 14 zile, inclusiv ziua cununiei", dosar[2])
        self.assertEqual(dupa_titlu["Programați cununia civilă la Starea Civilă"][:2], (6, 0))
        self.assertEqual(dupa_titlu["Publicați invitația digitală și trimiteți linkul invitaților"][:2], (3, 0))
        self.assertEqual(dupa_titlu["Trimiteți save-the-date invitaților"][:2], (8, 0))
        self.assertEqual(dupa_titlu["Termenul limită pentru confirmări (RSVP)"][:2], (1, 14))
        self.assertEqual(dupa_titlu["Lumânările și ce e nevoie pentru cununia religioasă, stabilite cu nașii"][:2],
                         (5, 0))
        self.assertEqual(dupa_titlu["Cereți parohiei lista actelor pentru cununia religioasă"][:2], (2, 0))
        self.assertFalse(any("declarația de căsătorie" in t for t in dupa_titlu))  # inclusă în dosar
        self.assertFalse(any("certificatele medicale" in t for t in dupa_titlu))  # nu la 3 săptămâni


class TermenTest(TestCase):
    def test_calcul_pe_luni_si_zile(self):
        nunta = date(2027, 12, 18)
        self.assertEqual(checklist.termen(nunta, 12, 0, AZI), date(2026, 12, 18))
        self.assertEqual(checklist.termen(nunta, 0, 14, AZI), date(2027, 12, 4))
        self.assertEqual(checklist.termen(nunta, 0, -14, AZI), date(2028, 1, 1))  # după nuntă

    def test_termen_in_trecut_devine_azi(self):
        self.assertEqual(checklist.termen(date(2027, 1, 10), 6, 0, AZI), AZI)

    def test_fara_data(self):
        self.assertIsNone(checklist.termen(None, 6, 0, AZI))


class GenerareTest(TestCase):
    def setUp(self):
        self.owner = creeaza_user("ana")

    def test_genereaza_toata_lista_o_singura_data(self):
        inv = Invitatie.objects.create(owner=self.owner, data_nunti=date.today() + timedelta(days=400))
        create = checklist.genereaza(inv)
        self.assertEqual(len(create), len(SARCINI))
        self.assertEqual(checklist.genereaza(inv), [])  # idempotent
        self.assertEqual(ChecklistTask.objects.filter(invitation=inv).count(), len(SARCINI))
        self.assertFalse(ChecklistTask.objects.filter(invitation=inv, deadline__isnull=True).exists())
        dosar = ChecklistTask.objects.get(invitation=inv, titlu__startswith="Analizele prenupțiale")
        self.assertEqual(dosar.deadline, inv.data_nunti - timedelta(days=14))
        self.assertIn("Verificați la primăria voastră", dosar.detalii)

    def test_nu_dubleaza_o_sarcina_existenta_dupa_titlu(self):
        inv = Invitatie.objects.create(owner=self.owner, data_nunti=date.today() + timedelta(days=400))
        ChecklistTask.objects.create(invitation=inv, titlu=checklist.sarcini()[0][2], order=1)
        self.assertEqual(len(checklist.genereaza(inv)), len(SARCINI) - 1)

    def test_onboarding_cu_data_estimata_genereaza_checklist_ul(self):
        from core.models import Profile
        Profile.objects.filter(user=self.owner).update(onboarding_done=False)
        self.owner.invitatii.all().delete()
        self.client.force_login(self.owner)
        an = date.today().year + 1
        self.client.post(reverse("onboarding"), {"prenume_mireasa": "Ana", "prenume_mire": "Ion",
                                                 "mod_data": "estimata", "luna_estimata": "9", "an_estimat": str(an),
                                                 "termeni": "on"})
        inv = Invitatie.objects.get(owner=self.owner)
        prima = ChecklistTask.objects.get(invitation=inv, titlu=checklist.sarcini()[0][2])
        self.assertEqual(prima.deadline, max(date.today(), date(an - 1, 9, 1)))
        self.assertEqual(ChecklistTask.objects.filter(invitation=inv).count(), len(SARCINI))

    def test_butonul_de_sugestii_foloseste_serviciul(self):
        estimata = (date.today() + timedelta(days=300)).replace(day=1)
        inv = Invitatie.objects.create(owner=self.owner, data_estimata=estimata)
        self.client.force_login(self.owner)
        r = self.client.post(reverse("checklist_suggestions"), {"inv": str(inv.pk)})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["created"], len(SARCINI))
        self.assertTrue(all(t["deadline"] for t in r.json()["tasks"]))

    def test_sugestii_fara_nicio_data(self):
        inv = Invitatie.objects.create(owner=self.owner)
        self.client.force_login(self.owner)
        r = self.client.post(reverse("checklist_suggestions"), {"inv": str(inv.pk)})
        self.assertEqual(r.status_code, 400)


class RecalculareTest(TestCase):
    def setUp(self):
        self.inv = Invitatie.objects.create(owner=creeaza_user("ana"),
                                            data_estimata=date(date.today().year + 2, 6, 1))
        checklist.genereaza(self.inv)

    def _termen(self, titlu):
        return ChecklistTask.objects.get(invitation=self.inv, titlu=titlu).deadline

    def test_data_exacta_recalculeaza_sarcinile_generate_si_nebifate(self):
        titlu_liber, titlu_bifat = checklist.sarcini()[-2][2], checklist.sarcini()[-3][2]
        ChecklistTask.objects.filter(invitation=self.inv, titlu=titlu_bifat).update(completed=True)
        bifat_inainte = self._termen(titlu_bifat)
        manual = ChecklistTask.objects.create(invitation=self.inv, titlu="Ceva al nostru",
                                              deadline=date(2030, 1, 1), order=99)

        exacta = date(date.today().year + 2, 6, 20)
        self.inv.data_nunti = exacta
        self.inv.save(update_fields=["data_nunti"])  # ca autosave-ul din editor

        luni, zile, _, _ = checklist.sarcini()[-2]
        self.assertEqual(self._termen(titlu_liber), checklist.termen(exacta, luni, zile))
        self.assertEqual(self._termen(titlu_bifat), bifat_inainte)  # bifată: neatinsă
        manual.refresh_from_db()
        self.assertEqual(manual.deadline, date(2030, 1, 1))  # manuală: neatinsă

    def test_salvarea_fara_schimbarea_datei_nu_recalculeaza(self):
        ChecklistTask.objects.filter(invitation=self.inv).update(deadline=date(2030, 1, 1))
        self.inv.oras = "Iași"
        self.inv.save()
        self.assertFalse(ChecklistTask.objects.filter(invitation=self.inv).exclude(deadline=date(2030, 1, 1))
                         .exists())

    def test_mutarea_datei_exacte_recalculeaza_din_nou(self):
        self.inv.data_nunti = date(date.today().year + 2, 6, 20)
        self.inv.save()
        self.inv.data_nunti = date(date.today().year + 2, 8, 20)
        self.inv.save()
        luni, zile, titlu, _ = checklist.sarcini()[-2]
        self.assertEqual(self._termen(titlu), checklist.termen(self.inv.data_nunti, luni, zile))


class AfisareDetaliiTest(TestCase):
    def test_detaliile_apar_in_pagina_si_in_json(self):
        owner = creeaza_user("ana")
        inv = Invitatie.objects.create(owner=owner, data_nunti=date.today() + timedelta(days=400))
        self.client.force_login(owner)
        r = self.client.post(reverse("checklist_suggestions"), {"inv": str(inv.pk)})
        self.assertTrue(any("primăria voastră" in t["detalii"] for t in r.json()["tasks"]))
        pagina = self.client.get(reverse("checklist") + f"?inv={inv.pk}")
        self.assertEqual(pagina.status_code, 200)
        self.assertContains(pagina, "Certificatul e valabil 14 zile, inclusiv ziua cununiei")
