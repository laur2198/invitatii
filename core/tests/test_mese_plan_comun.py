"""B86: planul de mese aparține invitației — mirii și colaboratorii văd și editează același plan."""
import json
from unittest import mock

from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase
from django.urls import reverse

from core.models import EventCollaborator, Raspunsuri, SeatingPlan

from .helpers import creeaza_invitatie, creeaza_user


def _colaborator(inv, nume, rol):
    user = creeaza_user(nume)
    EventCollaborator.objects.create(invitation=inv, user=user, email=user.email, accepted=True, role=rol)
    return user


class PlanComunTest(TestCase):
    def setUp(self):
        self.owner = creeaza_user("ana")
        self.inv = creeaza_invitatie(self.owner, cu_poze=False, pachet="complet")
        self.nas = _colaborator(self.inv, "nas", EventCollaborator.ROLE_NAS)
        self.api = reverse("organizare_mese_api") + f"?inv={self.inv.pk}"

    def _get(self, user):
        self.client.force_login(user)
        return self.client.get(self.api)

    def _post(self, user, data, versiune):
        self.client.force_login(user)
        return self.client.post(self.api, json.dumps({"data": data, "versiune": versiune}),
                                content_type="application/json")

    def test_mirii_si_nasul_lucreaza_pe_acelasi_plan(self):
        versiune = self._get(self.owner).json()["versiune"]
        masa = {"id": "t1", "name": "Masa nașilor", "capacity": 8, "guests": []}
        r = self._post(self.nas, {"tables": [masa], "unassigned": []}, versiune)
        self.assertEqual(r.status_code, 200)
        vazut_de_mireasa = self._get(self.owner).json()
        self.assertEqual(vazut_de_mireasa["data"]["tables"][0]["name"], "Masa nașilor")
        self.assertEqual(vazut_de_mireasa["versiune"], versiune + 1)
        plan = SeatingPlan.objects.get(invitatie=self.inv)
        self.assertEqual(plan.actualizat_de, self.nas)
        self.assertEqual(SeatingPlan.objects.count(), 1)

    def test_pagina_arata_acelasi_plan_tuturor(self):
        Raspunsuri.objects.create(invitatie=self.inv, confirmare=True, raspuns="da", nume="Pop", prenume="Ion",
                                  numar_persoane=2)
        for user in (self.owner, self.nas):
            with self.subTest(user=user.email):
                self.client.force_login(user)
                r = self.client.get(reverse("organizare_mese") + f"?inv={self.inv.pk}")
                self.assertEqual(r.status_code, 200)
                self.assertEqual(r.context["initial_state_data"]["unassigned"][0]["name"], "Pop Ion")
        self.assertEqual(SeatingPlan.objects.count(), 1)

    def test_conflict_de_versiune_nu_suprascrie(self):
        versiune = self._get(self.owner).json()["versiune"]
        self.assertEqual(self._post(self.owner, {"tables": [{"id": "a", "name": "A"}]}, versiune).status_code, 200)
        r = self._post(self.nas, {"tables": [{"id": "b", "name": "B"}]}, versiune)  # versiune veche
        self.assertEqual(r.status_code, 409)
        self.assertIn("modificat între timp", r.json()["error"])
        self.assertEqual(SeatingPlan.objects.get(invitatie=self.inv).data["tables"][0]["name"], "A")

    def test_fotograful_vede_dar_nu_modifica(self):
        fotograf = _colaborator(self.inv, "foto", EventCollaborator.ROLE_FOTOGRAF)
        versiune = self._get(fotograf).json()["versiune"]
        self.assertEqual(self._post(fotograf, {"tables": []}, versiune).status_code, 403)
        self.client.force_login(fotograf)
        self.assertFalse(self.client.get(reverse("organizare_mese") + f"?inv={self.inv.pk}").context["poate_edita"])

    def test_strainul_si_api_ul_fara_invitatie_dau_404(self):
        strain = creeaza_user("strain")
        creeaza_invitatie(strain, slug="alta", cu_poze=False)
        self.assertEqual(self._get(strain).status_code, 404)
        self.assertEqual(self._post(strain, {"tables": []}, 1).status_code, 404)
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(reverse("organizare_mese_api")).status_code, 404)
        self.assertEqual(SeatingPlan.objects.filter(invitatie__isnull=True).count(), 0)

    def test_exportul_colaboratorului_e_planul_cuplului(self):
        SeatingPlan.objects.create(invitatie=self.inv, actualizat_de=self.owner,
                                   data={"tables": [{"id": "t1", "name": "Masa mirilor", "capacity": 6,
                                                     "guests": []}], "unassigned": []})
        self.client.force_login(self.nas)
        with mock.patch("reportlab.pdfgen.canvas.Canvas.drawString") as scrie:
            r = self.client.get(reverse("mese_export_pdf") + f"?inv={self.inv.pk}")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(any("Masa mirilor" in str(apel.args) for apel in scrie.call_args_list))

    def test_stergerea_contului_colaboratorului_nu_sterge_planul(self):
        from core.services.cont import anonimizeaza_cont
        plan, _ = SeatingPlan.objects.get_or_create(invitatie=self.inv)
        SeatingPlan.objects.filter(pk=plan.pk).update(actualizat_de=self.nas)
        anonimizeaza_cont(self.nas)
        plan.refresh_from_db()
        self.assertTrue(SeatingPlan.objects.filter(pk=plan.pk).exists())


class MigratiePlanTest(TransactionTestCase):
    """0061–0063: pentru fiecare invitație rămâne planul owner-ului; copiile colaboratorilor dispar.
    Rulat și pe PostgreSQL (a prins ALTER TABLE în aceeași tranzacție cu ștergerile)."""

    INAINTE = [("core", "0060_plan_fara_limita_invitati")]
    DUPA = [("core", "0063_plan_mese_o_singura_invitatie")]

    def test_pastreaza_planul_ownerului(self):
        executor = MigrationExecutor(connection)
        executor.migrate(self.INAINTE)
        apps = executor.loader.project_state(self.INAINTE).apps
        User = apps.get_model("auth", "User")
        Invitatie = apps.get_model("core", "Invitatie")
        Plan = apps.get_model("core", "SeatingPlan")
        owner = User.objects.create(username="o", email="o@exemplu.ro")
        nas = User.objects.create(username="n", email="n@exemplu.ro")
        inv = Invitatie.objects.create(owner=owner)
        Plan.objects.create(owner=owner, invitatie=inv, data={"tables": [{"name": "al mirilor"}]})
        Plan.objects.create(owner=nas, invitatie=inv, data={"tables": [{"name": "copia nașului"}]})
        Plan.objects.create(owner=nas, invitatie=None, data={})
        doar_nas = Invitatie.objects.create(owner=owner)
        Plan.objects.create(owner=nas, invitatie=doar_nas, data={"tables": [{"name": "singurul"}]})

        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(self.DUPA)
        apps = executor.loader.project_state(self.DUPA).apps
        Plan = apps.get_model("core", "SeatingPlan")
        self.assertEqual(Plan.objects.count(), 2)
        self.assertEqual(Plan.objects.get(invitatie_id=inv.pk).data["tables"][0]["name"], "al mirilor")
        self.assertEqual(Plan.objects.get(invitatie_id=inv.pk).actualizat_de_id, owner.pk)
        self.assertEqual(Plan.objects.get(invitatie_id=doar_nas.pk).data["tables"][0]["name"], "singurul")

        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(executor.loader.graph.leaf_nodes())  # baza înapoi la zi pentru restul testelor
