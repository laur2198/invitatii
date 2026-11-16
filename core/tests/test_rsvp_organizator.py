"""Răspunsurile RSVP văzute de organizator: listă, filtre, adăugare manuală, export CSV, editare, ștergere, prezență."""
import csv
import io

from django.test import TestCase
from django.urls import reverse

from core.models import ActivityLog, GrupInvitati, Raspunsuri

from .helpers import creeaza_invitatie, creeaza_user

LISTA = reverse("raspunsurile_mele")


def _raspuns(inv, prenume, raspuns="da", persoane=1, **extra):
    return Raspunsuri.objects.create(invitatie=inv, prenume=prenume, nume="Pop", raspuns=raspuns,
                                     confirmare=raspuns == "da", numar_persoane=persoane, **extra)


class ListaRaspunsuriTest(TestCase):
    def setUp(self):
        self.owner = creeaza_user("ana")
        self.inv = creeaza_invitatie(self.owner, cu_poze=False)
        self.client.force_login(self.owner)
        self.grup = GrupInvitati.objects.create(invitatie=self.inv, nume="Familie")
        ion = _raspuns(self.inv, "Ion", "da", 2, mesaj="=HYPERLINK(1)")
        ion.grupuri.add(self.grup)
        _raspuns(self.inv, "Maria", "nu", 1)
        _raspuns(self.inv, "Dan", "poate", 3)

    def test_statistici(self):
        ctx = self.client.get(LISTA).context
        self.assertEqual((ctx["confirmed_people"], ctx["declined_people"], ctx["poate_people"], ctx["total_persons"]),
                         (2, 1, 3, 6))
        self.assertEqual((ctx["confirmed_pct"], ctx["declined_pct"], ctx["declined_count"], ctx["poate_count"]),
                         (33, 17, 1, 1))
        self.assertEqual(ctx["last7"], 3)

    def test_filtre_si_sortare(self):
        def prenume(**params):
            return [r.prenume for r in self.client.get(LISTA, params).context["raspunsuri"]]
        self.assertEqual(prenume(status="confirmat"), ["Ion"])
        self.assertEqual(prenume(status="nu_vine"), ["Maria"])
        self.assertEqual(prenume(status="poate"), ["Dan"])
        self.assertEqual(prenume(q="mar"), ["Maria"])
        self.assertEqual(prenume(grup=str(self.grup.pk)), ["Ion"])
        self.assertEqual(prenume(sort="-numar_persoane"), ["Dan", "Ion", "Maria"])
        self.assertEqual(len(prenume(sort="invalid", page="999")), 3)

    def test_grup_invalid_nu_da_500(self):
        self.assertEqual(self.client.get(LISTA, {"grup": "abc"}).status_code, 200)

    def test_export_csv(self):
        r = self.client.get(LISTA, {"export": "CSV", "status": "confirmat"})
        self.assertEqual(r["Content-Type"], "text/csv; charset=utf-8")
        randuri = list(csv.reader(io.StringIO(r.content.decode("utf-8"))))
        self.assertEqual(randuri[0][:3], ["Nume", "Prenume", "Răspuns"])
        self.assertEqual((len(randuri), randuri[1][1], randuri[1][2]), (2, "Ion", "Da, vin!"))

    def test_adaugare_manuala(self):
        date = {"invitatie_id": str(self.inv.pk), "prenume": "Nou", "nume": "X", "raspuns": "inventat",
                "numar_persoane": "0"}
        self.assertRedirects(self.client.post(LISTA, date), LISTA, fetch_redirect_response=False)
        nou = Raspunsuri.objects.get(prenume="Nou")
        self.assertEqual((nou.raspuns, nou.confirmare, nou.numar_persoane), ("da", True, 1))
        self.client.post(LISTA, {**date, "prenume": ""})  # fără prenume: nu se salvează
        self.assertEqual(Raspunsuri.objects.count(), 4)

    def test_adaugare_pe_invitatia_altuia_sau_id_invalid(self):
        strain = creeaza_invitatie(creeaza_user("altul"), slug="alta", cu_poze=False)
        date = {"prenume": "X", "nume": "Y"}
        self.assertEqual(self.client.post(LISTA, {**date, "invitatie_id": str(strain.pk)}).status_code, 404)
        self.assertEqual(self.client.post(LISTA, {**date, "invitatie_id": "nu-e-uuid"}).status_code, 404)
        self.assertEqual(self.client.post(LISTA, date).status_code, 404)
        self.assertFalse(Raspunsuri.objects.filter(invitatie=strain).exists())


class ActiuniRaspunsTest(TestCase):
    def setUp(self):
        self.owner = creeaza_user("ana")
        self.inv = creeaza_invitatie(self.owner, cu_poze=False)
        self.client.force_login(self.owner)
        self.r = _raspuns(self.inv, "Ion")
        self.grup = GrupInvitati.objects.create(invitatie=self.inv, nume="Familie")

    def test_editare_get_json(self):
        self.r.grupuri.add(self.grup)
        date = self.client.get(reverse("edit_raspuns", args=[self.r.pk])).json()
        self.assertEqual((date["prenume"], date["grupuri_selectate"]), ("Ion", [self.grup.pk]))
        self.assertEqual(date["grupuri_disponibile"][0]["nume"], "Familie")

    def test_editare_post(self):
        grup_strain = GrupInvitati.objects.create(
            invitatie=creeaza_invitatie(creeaza_user("altul"), slug="alta", cu_poze=False), nume="Străin")
        r = self.client.post(reverse("edit_raspuns", args=[self.r.pk]), {
            "raspuns": "nu", "prenume": " Ionel ", "numar_persoane": "x", "meniu": "vegan", "alergii": " nuci ",
            "grupuri[]": [self.grup.pk, grup_strain.pk], "next": "/invitati/raspunsuri/?status=nu_vine"})
        self.assertRedirects(r, "/invitati/raspunsuri/?status=nu_vine", fetch_redirect_response=False)
        self.r.refresh_from_db()
        self.assertEqual((self.r.raspuns, self.r.confirmare, self.r.prenume, self.r.numar_persoane, self.r.meniu,
                          self.r.alergii), ("nu", False, "Ionel", 1, "vegan", "nuci"))
        self.assertEqual(list(self.r.grupuri.all()), [self.grup])  # grupul altei invitații e ignorat

    def test_editare_raspuns_si_meniu_invalide_raman_neschimbate(self):
        self.client.post(reverse("edit_raspuns", args=[self.r.pk]), {"raspuns": "x", "meniu": "x"})
        self.r.refresh_from_db()
        self.assertEqual((self.r.raspuns, self.r.meniu), ("da", Raspunsuri._meta.get_field("meniu").default))

    def test_redirect_next_doar_local(self):
        for actiune in ("edit_raspuns", "toggle_present", "delete_raspuns"):
            raspuns = _raspuns(self.inv, f"T-{actiune}")
            with self.subTest(actiune=actiune):
                r = self.client.post(reverse(actiune, args=[raspuns.pk]), {"next": "//site-strain.ro/x"})
                self.assertRedirects(r, LISTA, fetch_redirect_response=False)

    def test_prezenta(self):
        url = reverse("toggle_present", args=[self.r.pk])
        r = self.client.post(url, HTTP_X_REQUESTED_WITH="XMLHttpRequest")
        self.assertEqual(r.json(), {"is_present": True})
        self.assertTrue(ActivityLog.objects.filter(action=ActivityLog.ACTION_RSVP_PRESENT).exists())
        r = self.client.post(url, {"next": "/invitati/raspunsuri/"})
        self.assertRedirects(r, "/invitati/raspunsuri/", fetch_redirect_response=False)
        self.r.refresh_from_db()
        self.assertFalse(self.r.is_present)

    def test_stergere_cu_next(self):
        r = self.client.post(reverse("delete_raspuns", args=[self.r.pk]), {"next": "/invitati/raspunsuri/?page=2"})
        self.assertRedirects(r, "/invitati/raspunsuri/?page=2", fetch_redirect_response=False)
        self.assertFalse(Raspunsuri.objects.filter(pk=self.r.pk).exists())

    def test_strainul_primeste_404(self):
        self.client.force_login(creeaza_user("altul"))
        for actiune in ("edit_raspuns", "toggle_present", "delete_raspuns"):
            with self.subTest(actiune=actiune):
                self.assertEqual(self.client.post(reverse(actiune, args=[self.r.pk])).status_code, 404)
