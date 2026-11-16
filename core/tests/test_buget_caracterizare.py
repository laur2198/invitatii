"""
Teste de caracterizare pentru bugetul invitației: fixează comportamentul ACTUAL al
paginii de sumar și al exportului PDF, înainte ca logica să fie mutată în servicii.
Orice diferență după refactorizare = schimbare de comportament.
"""
import json
import os
from datetime import date
from decimal import Decimal
from pathlib import Path
from unittest import mock

from django.test import TestCase
from django.urls import reverse
from reportlab.pdfgen.canvas import Canvas

from core.models import BudgetCategory, BudgetItem, Raspunsuri

from .helpers import creeaza_invitatie, creeaza_user

SNAPSHOT_PDF = Path(__file__).parent / "date" / "buget_pdf_desenat.json"
CATEGORII_IMPLICITE = [
    "Reception", "Apparel", "Photography", "Decorations", "Transportation",
    "Gifts", "Music", "Flowers", "Stationery / Printing", "Other Expenses",
]


class _BugetDeTest(TestCase):
    def setUp(self):
        self.user = creeaza_user("ana")
        self.inv = creeaza_invitatie(self.user, cu_poze=False)
        self.inv.data_nunti = date(2027, 6, 12)  # fix: titlul apare în PDF (snapshot stabil)
        self.inv.save(update_fields=["data_nunti"])
        self.cat_a = BudgetCategory.objects.create(event=self.inv, name="Locație", order=1)
        self.cat_b = BudgetCategory.objects.create(event=self.inv, name="Muzică", order=2)
        self.cat_c = BudgetCategory.objects.create(event=self.inv, name="Flori", order=3)
        BudgetItem.objects.create(category=self.cat_a, title="Sală",
                                  estimated_amount=Decimal("1000"), actual_amount=Decimal("600"))
        BudgetItem.objects.create(category=self.cat_b, title="Formație",
                                  estimated_amount=Decimal("500"), actual_amount=Decimal("700"))
        for confirmare, persoane in ((True, 2), (True, 3), (False, 4)):
            Raspunsuri.objects.create(invitatie=self.inv, confirmare=confirmare, nume="X",
                                      prenume="Y", numar_persoane=persoane)
        self.client.force_login(self.user)
        self.url = f"{reverse('budget_summary')}?inv={self.inv.id}"


class SumarBugetTest(_BugetDeTest):
    def test_totaluri_si_widgeturi(self):
        ctx = self.client.get(self.url).context
        self.assertEqual(ctx["overall"], {
            "estimated": Decimal("1500.00"), "actual": Decimal("1300.00"),
            "over_under": Decimal("200.00"),
        })
        self.assertEqual(ctx["widgets"], {
            "progress_pct": Decimal("1300.00") / Decimal("1500.00") * 100,
            "rsvp_yes": 5,
            "cost_per_guest": Decimal("1300.00") / Decimal(5),
        })
        self.assertEqual(ctx["currency_code"], "RON")
        self.assertEqual(ctx["inv_query"], f"inv={self.inv.id}")
        self.assertEqual(ctx["sidebar_active"], "budget")
        self.assertEqual(ctx["sidebar_active_invitation_id"], str(self.inv.id))
        self.assertEqual(ctx["current_invitation"], self.inv)

    def test_categorii_grafic_si_donut(self):
        ctx = self.client.get(self.url).context
        self.assertEqual(
            [(c.name, c.estimated_sum, c.actual_sum, c.over_under_sum) for c in ctx["categories"]],
            [("Locație", Decimal("1000"), Decimal("600"), Decimal("400")),
             ("Muzică", Decimal("500"), Decimal("700"), Decimal("-200")),
             ("Flori", Decimal("0.00"), Decimal("0.00"), Decimal("0.00"))],
        )
        self.assertEqual(ctx["chart_max"], Decimal("1000"))
        self.assertEqual(
            [(r["name"], r["estimated_pct"], r["actual_pct"]) for r in ctx["chart_rows"]],
            [("Locație", Decimal("100"), Decimal("60")), ("Muzică", Decimal("50"), Decimal("70")),
             ("Flori", Decimal("0"), Decimal("0"))],
        )
        self.assertEqual(json.loads(ctx["donut_json"]), {
            "labels": ["Locație", "Muzică"], "data": [600.0, 700.0],
            "colors": ["#172a1e", "#566342"],
        })
        self.assertTemplateUsed(self.client.get(self.url), "dashboard/budget/summary.html")

    def test_fara_cheltuieli_grafic_neutru(self):
        BudgetItem.objects.all().delete()
        ctx = self.client.get(self.url).context
        self.assertEqual(ctx["chart_max"], Decimal("1.00"))
        self.assertEqual(ctx["widgets"]["progress_pct"], Decimal("0.00"))
        self.assertEqual(json.loads(ctx["donut_json"])["data"], [])

    def test_schimbarea_monedei(self):
        response = self.client.post(self.url, {"currency": "EUR"})
        self.assertRedirects(response, self.url, fetch_redirect_response=False)
        self.inv.refresh_from_db()
        self.assertEqual(self.inv.currency, "EUR")
        self.assertEqual(self.client.get(self.url).context["currency_code"], "EUR")

    def test_categoriile_implicite_la_prima_deschidere(self):
        noua = creeaza_invitatie(self.user, slug="alta", cu_poze=False)
        self.client.get(f"{reverse('budget_summary')}?inv={noua.id}")
        self.assertEqual(
            list(BudgetCategory.objects.filter(event=noua).order_by("order").values_list("name", flat=True)),
            CATEGORII_IMPLICITE,
        )

    def test_acces(self):
        alt = creeaza_user("altul")
        self.client.force_login(alt)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        # Comportament actual (B46): fără nicio invitație → 404, nu redirect spre creare.
        self.assertEqual(self.client.get(reverse("budget_summary")).status_code, 404)


class ExportPdfBugetTest(_BugetDeTest):
    def _desenat(self):
        apeluri = []
        metode = ("drawString", "drawRightString", "drawCentredString")
        originale = {m: getattr(Canvas, m) for m in metode}

        def inregistreaza(nume):
            def f(canvas, x, y, text, *args, **kwargs):
                apeluri.append([nume, round(x, 2), round(y, 2), text])
                return originale[nume](canvas, x, y, text, *args, **kwargs)
            return f

        with mock.patch.multiple(Canvas, **{m: inregistreaza(m) for m in metode}):
            response = self.client.get(f"{reverse('budget_export_pdf')}?inv={self.inv.id}")
        return response, apeluri

    def test_pdf_raspuns_si_text_desenat(self):
        response, desenat = self._desenat()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertEqual(response["Content-Disposition"], 'attachment; filename="buget-ana-si-mihai.pdf"')
        self.assertTrue(b"".join(response).startswith(b"%PDF"))
        if os.environ.get("ACTUALIZEAZA_SNAPSHOT"):  # doar la crearea intenționată a snapshot-ului
            SNAPSHOT_PDF.parent.mkdir(exist_ok=True)
            SNAPSHOT_PDF.write_text(json.dumps(desenat, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        asteptat = json.loads(SNAPSHOT_PDF.read_text(encoding="utf-8"))
        self.assertEqual(desenat, asteptat)

    def test_pdf_acces(self):
        self.client.force_login(creeaza_user("altul"))
        self.assertEqual(self.client.get(f"{reverse('budget_export_pdf')}?inv={self.inv.id}").status_code, 404)
