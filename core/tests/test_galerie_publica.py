"""Pagina publică a galeriei (galerie_publica_viewer): context, media vizibile, preview, acces."""
from django.test import TestCase
from django.urls import reverse

from core.models import GalleryMedia, Invitatie
from core.services.galerie_acces import _gallery_session_key

from .helpers import creeaza_invitatie, creeaza_user


class GaleriePublicaTest(TestCase):
    def setUp(self):
        self.owner = creeaza_user("ana")
        self.inv = creeaza_invitatie(self.owner, cu_poze=False)
        self.slug = self.inv.link_personalizat
        self.url = reverse("galerie_publica", kwargs={"slug_or_id": self.slug})
        self.aprobata = GalleryMedia.objects.create(invitation=self.inv, owner=self.owner,
                                                    file="g/a.jpg", approved=True)
        GalleryMedia.objects.create(invitation=self.inv, owner=self.owner, file="g/b.jpg", approved=False)

    def test_pagina_seteaza_cookie_ul_csrf(self):
        """B89: JS-ul face POST (acces, guestbook, upload) cu tokenul din cookie; fără el → 403 HTML."""
        response = self.client.get(self.url)
        self.assertIn("csrftoken", response.cookies)

    def test_vizitator_vede_doar_media_aprobate(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "public/gallery_public.html")
        ctx = response.context
        self.assertEqual([m["id"] for m in ctx["media_json"]], [str(self.aprobata.id)])
        self.assertFalse(ctx["preview_mode"])
        self.assertEqual((ctx["upload_endpoint"], ctx["message_endpoint"], ctx["gallery_access_url"]), ("", "", ""))
        album = ctx["album_json"]
        self.assertEqual((album["slug_public"], album["visibility"], album["allow_guest_upload"]),
                         (self.slug, "link", False))
        self.assertEqual(album["cover_url"], ctx["media_json"][0]["url_web"])  # fără copertă: prima poză
        self.assertEqual(ctx["guest_upload_endpoint"],
                         reverse("galerie_publica_guest_upload", kwargs={"slug_or_id": self.slug}))

    def test_preview_doar_pentru_proprietar(self):
        self.client.force_login(creeaza_user("altul"))
        self.assertFalse(self.client.get(self.url + "?preview=1").context["preview_mode"])
        self.client.force_login(self.owner)
        ctx = self.client.get(self.url + "?preview=da").context
        self.assertTrue(ctx["preview_mode"])
        self.assertTrue(ctx["album_json"]["allow_guest_upload"])
        self.assertEqual(ctx["upload_endpoint"],
                         reverse("galerie_publica_upload_api", kwargs={"slug_or_id": self.slug}))
        self.assertNotEqual(ctx["message_endpoint"], "")

    def test_token_in_sesiune_si_mesaj_pentru_invitati(self):
        Invitatie.objects.filter(pk=self.inv.pk).update(gallery_guest_message="Mulțumim!")
        sesiune = self.client.session
        sesiune[_gallery_session_key(self.inv.id)] = "tok"
        sesiune.save()
        ctx = self.client.get(self.url).context
        self.assertIn("tok", ctx["gallery_access_url"])
        self.assertEqual((ctx["album_json"]["guest_message"], ctx["album_json"]["guest_message_variant"]),
                         ("Mulțumim!", "important"))

    def test_invitatie_inexistenta(self):
        response = self.client.get(reverse("galerie_publica", kwargs={"slug_or_id": "nu-exista"}))
        self.assertEqual(response.status_code, 404)
