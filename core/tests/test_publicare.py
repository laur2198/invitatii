"""Publicarea invitației: nepublicată = 404 pentru public, previzualizare pentru echipă; doar owner-ul publică."""
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from core.models import EventCollaborator, GuestbookMessage, Raspunsuri
from core.services import publicare
from core.views.decoratori import ROBOTS

from .helpers import creeaza_invitatie, creeaza_user, fara_loguri
from .test_verificare_email import _verifica

SLUG = "ana-si-mihai"


def _rute_publice():
    """(metodă, URL) pentru tot ce vede un invitat: invitația, RSVP-ul, galeria și API-urile ei."""
    g = lambda nume: reverse(nume, kwargs={"slug_or_id": SLUG})  # noqa: E731
    return [
        ("get", reverse("inv_publica", kwargs={"slug_or_id": SLUG})),
        ("post", reverse("inv_publica", kwargs={"slug_or_id": SLUG})),
        ("get", reverse("rsvp_confirmare", kwargs={"slug_or_id": SLUG})),
        ("post", reverse("rsvp_confirmare", kwargs={"slug_or_id": SLUG})),
        ("get", g("galerie_publica")),
        ("post", g("galerie_publica_access_api")),
        ("get", g("galerie_publica_media_api")),
        ("get", g("galerie_guestbook")),
        ("post", g("galerie_guestbook")),
        ("post", g("galerie_publica_guest_upload")),
        ("get", g("galerie_download_zip_guest") + "?token=x"),
        ("post", g("galerie_cerere_stergere")),
        ("get", g("timeline_public")),
    ]


class NepublicataTest(TestCase):
    def setUp(self):
        self.owner = creeaza_user("ana")
        self.inv = creeaza_invitatie(self.owner, slug=SLUG, cu_poze=False, publicata=False)

    def _cere(self, metoda, url, **extra):
        with fara_loguri():
            return getattr(self.client, metoda)(url, {"raspuns": "da", "prenume": "Ion", "nume": "Pop",
                                                     "mesaj": "Felicitări", "nume_autor": "Ion"}, **extra)

    def test_toate_rutele_publice_dau_404_pentru_anonim(self):
        for metoda, url in _rute_publice():
            with self.subTest(metoda=metoda, url=url):
                self.assertEqual(self._cere(metoda, url).status_code, 404)
        self.assertFalse(Raspunsuri.objects.exists())
        self.assertFalse(GuestbookMessage.objects.exists())

    def test_alt_user_logat_primeste_tot_404(self):
        self.client.force_login(creeaza_user("strain"))
        for metoda, url in _rute_publice():
            with self.subTest(metoda=metoda, url=url):
                self.assertEqual(self._cere(metoda, url).status_code, 404)

    def test_uuid_ul_nu_ocoleste_publicarea(self):
        self.assertEqual(self.client.get(reverse("inv_publica", kwargs={"slug_or_id": str(self.inv.id)}))
                         .status_code, 404)

    def test_owner_vede_previzualizarea_cu_banner(self):
        self.client.force_login(self.owner)
        r = self.client.get(reverse("inv_publica", kwargs={"slug_or_id": SLUG}))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Previzualizare — invitația nu e publicată")
        self.assertEqual(self.client.get(reverse("galerie_publica", kwargs={"slug_or_id": SLUG})).status_code, 200)

    def test_colaboratorul_vede_previzualizarea(self):
        nas = creeaza_user("nas")
        EventCollaborator.objects.create(invitation=self.inv, user=nas, email=nas.email, accepted=True,
                                         role=EventCollaborator.ROLE_NAS)
        self.client.force_login(nas)
        self.assertContains(self.client.get(reverse("inv_publica", kwargs={"slug_or_id": SLUG})),
                            "Previzualizare")

    def test_colaboratorul_neacceptat_nu_vede(self):
        nas = creeaza_user("nas")
        EventCollaborator.objects.create(invitation=self.inv, user=nas, email=nas.email, accepted=False)
        self.client.force_login(nas)
        self.assertEqual(self.client.get(reverse("inv_publica", kwargs={"slug_or_id": SLUG})).status_code, 404)

    def test_in_previzualizare_rsvp_ul_nu_salveaza(self):
        self.client.force_login(self.owner)
        for nume in ("inv_publica", "rsvp_confirmare"):
            with self.subTest(ruta=nume):
                r = self._cere("post", reverse(nume, kwargs={"slug_or_id": SLUG}))
                self.assertEqual(r.status_code, 302)
        self.assertFalse(Raspunsuri.objects.exists())


class PublicaTest(TestCase):
    def setUp(self):
        self.owner = creeaza_user("ana")
        _verifica(self.owner)
        self.inv = creeaza_invitatie(self.owner, slug=SLUG, cu_poze=False, publicata=False)
        self.url = reverse("invitatie_publicare", kwargs={"pk": self.inv.pk})

    def test_owner_publica_si_invitatia_devine_publica(self):
        self.client.force_login(self.owner)
        self.client.post(self.url)
        self.inv.refresh_from_db()
        self.assertTrue(self.inv.e_publicata)
        self.client.logout()
        r = self.client.get(reverse("inv_publica", kwargs={"slug_or_id": SLUG}))
        self.assertEqual(r.status_code, 200)
        self.assertNotContains(r, "Previzualizare")

    def test_republicarea_pastreaza_data_primei_publicari(self):
        self.client.force_login(self.owner)
        self.client.post(self.url)
        self.inv.refresh_from_db()
        prima = self.inv.publicata_la
        self.client.post(self.url)
        self.inv.refresh_from_db()
        self.assertEqual(self.inv.publicata_la, prima)

    def test_retragerea_ascunde_din_nou(self):
        self.client.force_login(self.owner)
        self.client.post(self.url)
        self.client.post(reverse("invitatie_retragere", kwargs={"pk": self.inv.pk}))
        self.inv.refresh_from_db()
        self.assertFalse(self.inv.e_publicata)

    def test_doar_post(self):
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(self.url).status_code, 405)

    def test_colaboratorul_si_strainul_nu_pot_publica_sau_retrage(self):
        nas = creeaza_user("nas")
        _verifica(nas)
        EventCollaborator.objects.create(invitation=self.inv, user=nas, email=nas.email, accepted=True,
                                         role=EventCollaborator.ROLE_ADMIN)
        for user in (nas, creeaza_user("strain")):
            with self.subTest(user=user.username):
                self.client.force_login(user)
                self.assertEqual(self.client.post(self.url).status_code, 404)
                self.assertEqual(self.client.post(reverse("invitatie_retragere", kwargs={"pk": self.inv.pk}))
                                 .status_code, 404)
        self.inv.refresh_from_db()
        self.assertFalse(self.inv.e_publicata)

    def test_anonim_e_trimis_la_login(self):
        self.assertEqual(self.client.post(self.url).status_code, 302)
        self.inv.refresh_from_db()
        self.assertFalse(self.inv.e_publicata)

    def test_hub_arata_butonul_doar_owner_ului(self):
        self.client.force_login(self.owner)
        hub = reverse("invitatie_hub", kwargs={"pk": self.inv.pk})
        self.assertContains(self.client.get(hub), "Publică invitația")
        nas = creeaza_user("nas")
        EventCollaborator.objects.create(invitation=self.inv, user=nas, email=nas.email, accepted=True)
        self.client.force_login(nas)
        self.assertNotContains(self.client.get(hub), "Publică invitația")

    def test_serviciul_refuza_non_owner(self):
        strain = User.objects.create_user("x", "x@exemplu.ro", "p")
        self.assertEqual(publicare.publica(strain, self.inv), [publicare.MOTIV_DOAR_OWNER])
        self.assertFalse(publicare.retrage(strain, self.inv))


class DesfasuratorPublicTest(TestCase):
    """B82: /inv/<x>/timeline/ — fără publicare, fără parolă, iar un id care nu e UUID dădea 500."""

    def test_id_invalid_404_nu_500(self):
        with fara_loguri():
            r = self.client.get(reverse("timeline_public", kwargs={"slug_or_id": "nu-exista"}))
        self.assertEqual(r.status_code, 404)

    def test_parola_si_publicare(self):
        from django.contrib.auth.hashers import make_password
        inv = creeaza_invitatie(creeaza_user("ana"), slug=SLUG, cu_poze=False)
        url = reverse("timeline_public", kwargs={"slug_or_id": SLUG})
        r = self.client.get(url)
        self.assertEqual((r.status_code, r["X-Robots-Tag"]), (200, ROBOTS))
        inv.access_password = make_password("secret")
        inv.save(update_fields=["access_password"])
        self.assertRedirects(self.client.get(url), reverse("inv_publica", kwargs={"slug_or_id": SLUG}),
                             fetch_redirect_response=False)


class NoindexTest(TestCase):
    """B80: invitația, RSVP-ul și galeria nu se indexează, indiferent de șablon."""

    def test_header_x_robots_tag(self):
        inv = creeaza_invitatie(creeaza_user("ana"), slug=SLUG, cu_poze=False)
        for nume in ("inv_publica", "rsvp_confirmare", "galerie_publica"):
            with self.subTest(ruta=nume):
                r = self.client.get(reverse(nume, kwargs={"slug_or_id": inv.link_personalizat}))
                self.assertEqual(r.status_code, 200)
                self.assertEqual(r["X-Robots-Tag"], ROBOTS)


class ListaTest(TestCase):
    def test_filtrul_si_eticheta_urmeaza_publicarea_nu_rsvp_ul(self):
        owner = creeaza_user("ana")
        publicata = creeaza_invitatie(owner, slug="publicata", cu_poze=False)
        draft = creeaza_invitatie(owner, slug="draft", cu_poze=False, publicata=False)  # RSVP activ, nepublicată
        self.client.force_login(owner)
        live = self.client.get(reverse("invitatiile_mele") + "?status=live")
        self.assertEqual([i.pk for i in live.context["page_obj"]], [publicata.pk])
        draft_r = self.client.get(reverse("invitatiile_mele") + "?status=draft")
        self.assertEqual([i.pk for i in draft_r.context["page_obj"]], [draft.pk])
        self.assertContains(draft_r, "Nepublicată")
