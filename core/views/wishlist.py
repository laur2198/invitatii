"""
Faza 7.5 — Wishlist / Listă cadouri.
"""
import json
import logging

from django.contrib.auth.decorators import login_required
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_http_methods, require_POST

from core.models import Invitatie, ProdusWishlist
from core.services.acces import _get_accessible_events, _get_selected_event
from core.services.parametri import uuid_valid

logger = logging.getLogger(__name__)


def _get_invitation_public(slug_or_id):
    inv = Invitatie.objects.filter(link_personalizat=slug_or_id).first()
    if not inv:
        inv = get_object_or_404(Invitatie, id=slug_or_id)
    return inv


def _get_inv_from_body(request):
    try:
        data = json.loads(request.body)
    except (json.JSONDecodeError, AttributeError):
        data = {}
    inv_id = uuid_valid(data.get("inv") or request.GET.get("inv"))
    if not inv_id:
        return None, data
    accessible = _get_accessible_events(request.user)
    return accessible.filter(id=inv_id).first(), data


# ── Dashboard organizator ────────────────────────────────────────────────────

@login_required
def wishlist_dashboard(request):
    inv, accessible, found = _get_selected_event(request)
    if not found or not inv:
        raise Http404

    produse = ProdusWishlist.objects.filter(invitation=inv)
    return render(request, "utilizator/wishlist.html", {
        "invitation": inv,
        "available_invitations": accessible,
        "produse": produse,
        "total": produse.count(),
        "rezervate": produse.filter(rezervat=True).count(),
        "current": "wishlist",
    })


@login_required
@require_POST
def wishlist_produs_create(request):
    inv, data = _get_inv_from_body(request)
    if not inv:
        return JsonResponse({"error": "Invitație invalidă"}, status=400)

    titlu = (data.get("titlu") or "").strip()
    if not titlu:
        return JsonResponse({"error": "Titlul este obligatoriu"}, status=400)

    last_order = (ProdusWishlist.objects.filter(invitation=inv).order_by("-order")
                  .values_list("order", flat=True).first() or 0)
    produs = ProdusWishlist.objects.create(
        invitation=inv,
        titlu=titlu,
        link=(data.get("link") or "").strip(),
        imagine_url=(data.get("imagine_url") or "").strip(),
        pret_estimativ=data.get("pret_estimativ") or None,
        order=last_order + 1,
    )
    return JsonResponse(_serialize_owner(produs), status=201)


@login_required
@require_http_methods(["POST", "DELETE"])
def wishlist_produs_edit(request, produs_id):
    produs = get_object_or_404(ProdusWishlist, id=produs_id)
    accessible = _get_accessible_events(request.user)
    if not accessible.filter(id=produs.invitation_id).exists():
        return JsonResponse({"error": "Acces interzis"}, status=403)

    if request.method == "DELETE":
        produs.delete()
        return JsonResponse({"ok": True})

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Date invalide"}, status=400)

    if "titlu" in data:
        produs.titlu = data["titlu"].strip() or produs.titlu
    if "link" in data:
        produs.link = data["link"].strip()
    if "imagine_url" in data:
        produs.imagine_url = data["imagine_url"].strip()
    if "pret_estimativ" in data:
        produs.pret_estimativ = data["pret_estimativ"] or None
    produs.save()
    return JsonResponse(_serialize_owner(produs))


# ── Public ───────────────────────────────────────────────────────────────────

def wishlist_public_api(request, slug_or_id):
    inv = _get_invitation_public(slug_or_id)
    produse = ProdusWishlist.objects.filter(invitation=inv)
    return JsonResponse({"produse": [_serialize_public(p) for p in produse]})


@require_POST
def wishlist_rezerva_api(request, slug_or_id, produs_id):
    inv = _get_invitation_public(slug_or_id)
    produs = get_object_or_404(ProdusWishlist, id=produs_id, invitation=inv)

    if produs.rezervat:
        return JsonResponse({"error": "Produsul este deja rezervat"}, status=400)

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Date invalide"}, status=400)

    nume = (data.get("nume") or "").strip()
    if not nume:
        return JsonResponse({"error": "Numele este obligatoriu"}, status=400)

    produs.rezervat = True
    produs.rezervat_de = nume
    produs.save()
    return JsonResponse({"ok": True})


@login_required
@require_POST
def wishlist_fetch_url_api(request):
    """Extrage og:title și og:image dintr-un URL și le returnează."""
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Date invalide"}, status=400)

    url = (data.get("url") or "").strip()
    if not url or not url.startswith(("http://", "https://")):
        return JsonResponse({"error": "URL invalid"}, status=400)

    from html.parser import HTMLParser

    import requests as req

    try:

        class MetaParser(HTMLParser):
            def __init__(self):
                super().__init__()
                self.title = ""
                self.image = ""
                self._in_title = False

            def handle_starttag(self, tag, attrs):
                attrs = dict(attrs)
                prop = attrs.get("property", "") or attrs.get("name", "")
                if tag == "meta":
                    if prop in ("og:title", "twitter:title") and not self.title:
                        self.title = attrs.get("content", "")
                    if prop in ("og:image", "twitter:image") and not self.image:
                        self.image = attrs.get("content", "")
                if tag == "title":
                    self._in_title = True

            def handle_endtag(self, tag):
                if tag == "title":
                    self._in_title = False

            def handle_data(self, data):
                if self._in_title and not self.title:
                    self.title = data.strip()

        r = req.get(url, timeout=5, headers={"User-Agent": "Mozilla/5.0"}, allow_redirects=True)
        r.raise_for_status()
        parser = MetaParser()
        parser.feed(r.text[:50000])
        return JsonResponse({"titlu": parser.title, "imagine_url": parser.image})
    except (req.RequestException, ValueError) as exc:
        logger.warning("Wishlist: preluarea URL-ului a eșuat: %s", type(exc).__name__)
        return JsonResponse({"error": f"Nu s-a putut accesa URL-ul: {exc}"}, status=400)


def _serialize_owner(p):
    return {
        "id": p.id, "titlu": p.titlu, "link": p.link, "imagine_url": p.imagine_url,
        "pret_estimativ": str(p.pret_estimativ) if p.pret_estimativ else None,
        "rezervat": p.rezervat, "rezervat_de": p.rezervat_de, "order": p.order,
    }


def _serialize_public(p):
    return {
        "id": p.id, "titlu": p.titlu, "link": p.link, "imagine_url": p.imagine_url,
        "pret_estimativ": str(p.pret_estimativ) if p.pret_estimativ else None,
        "rezervat": p.rezervat,
    }
