"""
Faza 7.1 — Playlist colaborativ pentru DJ.
"""
import json

from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_POST, require_http_methods

from core.models import Invitatie, MelodieSugerate, VotMelodie
from ._base import _get_selected_event, _get_accessible_events


def _get_invitation_public(slug_or_id):
    inv = Invitatie.objects.filter(link_personalizat=slug_or_id).first()
    if not inv:
        inv = get_object_or_404(Invitatie, id=slug_or_id)
    return inv


# ── Public ───────────────────────────────────────────────────────────────────

def playlist_public_api(request, slug_or_id):
    inv = _get_invitation_public(slug_or_id)
    if not request.session.session_key:
        request.session.create()
    session = request.session.session_key

    melodii = MelodieSugerate.objects.filter(invitation=inv)
    voted_ids = set(VotMelodie.objects.filter(
        melodie__invitation=inv, session_key=session
    ).values_list("melodie_id", flat=True))

    return JsonResponse({"melodii": [_serialize_public(m, m.id in voted_ids) for m in melodii]})


@require_POST
def playlist_sugestie_api(request, slug_or_id):
    inv = _get_invitation_public(slug_or_id)

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Date invalide"}, status=400)

    titlu = (data.get("titlu") or "").strip()
    artist = (data.get("artist") or "").strip()
    sugerat_de = (data.get("sugerat_de") or "").strip()
    mesaj_dj = (data.get("mesaj_dj") or "").strip()[:500]

    if not titlu or not artist or not sugerat_de:
        return JsonResponse({"error": "Titlul, artistul și numele sunt obligatorii"}, status=400)

    melodie = MelodieSugerate.objects.create(
        invitation=inv, titlu=titlu, artist=artist,
        sugerat_de=sugerat_de, mesaj_dj=mesaj_dj,
    )
    return JsonResponse(_serialize_public(melodie, False), status=201)


@require_POST
def playlist_vot_api(request, slug_or_id, melodie_id):
    inv = _get_invitation_public(slug_or_id)
    melodie = get_object_or_404(MelodieSugerate, id=melodie_id, invitation=inv)

    if not request.session.session_key:
        request.session.create()
    session = request.session.session_key

    with transaction.atomic():
        vot, created = VotMelodie.objects.get_or_create(melodie=melodie, session_key=session)
        if created:
            MelodieSugerate.objects.filter(id=melodie_id).update(votes=melodie.votes + 1)
            voted = True
        else:
            vot.delete()
            MelodieSugerate.objects.filter(id=melodie_id).update(votes=max(0, melodie.votes - 1))
            voted = False

    melodie.refresh_from_db()
    return JsonResponse({"votes": melodie.votes, "voted": voted})


# ── Dashboard organizator ────────────────────────────────────────────────────

@login_required
def playlist_dashboard(request):
    inv, accessible, found = _get_selected_event(request)
    if not found or not inv:
        raise Http404

    melodii = MelodieSugerate.objects.filter(invitation=inv)
    return render(request, "utilizator/playlist.html", {
        "invitation": inv,
        "available_invitations": accessible,
        "melodii": melodii,
        "total": melodii.count(),
        "current": "playlist",
    })


@login_required
@require_http_methods(["DELETE"])
def playlist_sterge_api(request, melodie_id):
    melodie = get_object_or_404(MelodieSugerate, id=melodie_id)
    accessible = _get_accessible_events(request.user)
    if not accessible.filter(id=melodie.invitation_id).exists():
        return JsonResponse({"error": "Acces interzis"}, status=403)
    melodie.delete()
    return JsonResponse({"ok": True})


def _serialize_public(m, voted):
    return {
        "id": m.id, "titlu": m.titlu, "artist": m.artist,
        "sugerat_de": m.sugerat_de, "mesaj_dj": m.mesaj_dj,
        "votes": m.votes, "voted": voted,
    }
