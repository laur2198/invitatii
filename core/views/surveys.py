"""
Faza 7.2 — Sondaje & Votare.
"""
import json
from django.contrib.auth.decorators import login_required
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.http import require_POST, require_http_methods

from core.models import Invitatie, OptiuneSondaj, RaspunsSondaj, Sondaj
from ._base import _get_selected_event, _get_accessible_events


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
    inv_id = data.get("inv") or request.GET.get("inv") or ""
    if not inv_id:
        return None, data
    accessible = _get_accessible_events(request.user)
    return accessible.filter(id=inv_id).first(), data


# ── Dashboard organizator ────────────────────────────────────────────────────

@login_required
def sondaje_dashboard(request):
    inv, accessible, found = _get_selected_event(request)
    if not found or not inv:
        raise Http404

    sondaje = Sondaj.objects.filter(invitation=inv).prefetch_related("optiuni", "optiuni__raspunsuri", "raspunsuri_sondaj")
    return render(request, "utilizator/sondaje.html", {
        "invitation": inv,
        "available_invitations": accessible,
        "sondaje": sondaje,
        "current": "sondaje",
    })


@login_required
@require_POST
def sondaj_create(request):
    inv, data = _get_inv_from_body(request)
    if not inv:
        return JsonResponse({"error": "Invitație invalidă"}, status=400)

    intrebare = (data.get("intrebare") or "").strip()
    tip = data.get("tip", "simpla")
    if not intrebare:
        return JsonResponse({"error": "Întrebarea este obligatorie"}, status=400)
    if tip not in dict(Sondaj.TIP_CHOICES):
        return JsonResponse({"error": "Tip invalid"}, status=400)

    sondaj = Sondaj.objects.create(invitation=inv, intrebare=intrebare, tip=tip)
    for i, text in enumerate(data.get("optiuni", [])):
        if text.strip():
            OptiuneSondaj.objects.create(sondaj=sondaj, text=text.strip(), order=i)

    return JsonResponse(_serialize_sondaj(sondaj), status=201)


@login_required
@require_http_methods(["POST", "DELETE"])
def sondaj_edit(request, sondaj_id):
    sondaj = get_object_or_404(Sondaj, id=sondaj_id)
    accessible = _get_accessible_events(request.user)
    if not accessible.filter(id=sondaj.invitation_id).exists():
        return JsonResponse({"error": "Acces interzis"}, status=403)

    if request.method == "DELETE":
        sondaj.delete()
        return JsonResponse({"ok": True})

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Date invalide"}, status=400)

    if "activ" in data:
        sondaj.activ = bool(data["activ"])
    sondaj.save()
    return JsonResponse(_serialize_sondaj(sondaj))


# ── Public ───────────────────────────────────────────────────────────────────

def sondaj_public_api(request, slug_or_id):
    inv = _get_invitation_public(slug_or_id)
    if not request.session.session_key:
        request.session.create()
    session = request.session.session_key

    sondaje = Sondaj.objects.filter(invitation=inv, activ=True).prefetch_related("optiuni")
    voted_ids = set(RaspunsSondaj.objects.filter(
        sondaj__invitation=inv, session_key=session
    ).values_list("sondaj_id", flat=True))

    result = []
    for s in sondaje:
        if s.expira_la and s.expira_la < timezone.now():
            continue
        result.append({
            "id": s.id, "intrebare": s.intrebare, "tip": s.tip,
            "voted": s.id in voted_ids,
            "optiuni": [{"id": o.id, "text": o.text} for o in s.optiuni.all()],
        })
    return JsonResponse({"sondaje": result})


@require_POST
def sondaj_raspunde_api(request, slug_or_id, sondaj_id):
    inv = _get_invitation_public(slug_or_id)
    sondaj = get_object_or_404(Sondaj, id=sondaj_id, invitation=inv, activ=True)

    if sondaj.expira_la and sondaj.expira_la < timezone.now():
        return JsonResponse({"error": "Sondajul a expirat"}, status=400)

    if not request.session.session_key:
        request.session.create()
    session = request.session.session_key

    if RaspunsSondaj.objects.filter(sondaj=sondaj, session_key=session).exists():
        return JsonResponse({"error": "Ai răspuns deja la acest sondaj"}, status=400)

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Date invalide"}, status=400)

    if sondaj.tip in ("simpla", "multipla"):
        optiune_ids = data.get("optiuni", [])
        if not optiune_ids:
            return JsonResponse({"error": "Selectează cel puțin o opțiune"}, status=400)
        if sondaj.tip == "simpla":
            optiune_ids = optiune_ids[:1]
        for oid in optiune_ids:
            opt = get_object_or_404(OptiuneSondaj, id=oid, sondaj=sondaj)
            RaspunsSondaj.objects.create(sondaj=sondaj, optiune=opt, session_key=session)
    elif sondaj.tip == "rating":
        rating = data.get("rating")
        if rating not in [1, 2, 3, 4, 5]:
            return JsonResponse({"error": "Rating 1–5 obligatoriu"}, status=400)
        RaspunsSondaj.objects.create(sondaj=sondaj, rating=rating, session_key=session)
    elif sondaj.tip == "text":
        text = (data.get("text") or "").strip()
        if not text:
            return JsonResponse({"error": "Textul este obligatoriu"}, status=400)
        RaspunsSondaj.objects.create(sondaj=sondaj, raspuns_text=text, session_key=session)

    return JsonResponse({"ok": True})


def _serialize_sondaj(s):
    total = RaspunsSondaj.objects.filter(sondaj=s).values("session_key").distinct().count()
    return {
        "id": s.id, "intrebare": s.intrebare, "tip": s.tip, "activ": s.activ,
        "total_raspunsuri": total,
        "optiuni": [{"id": o.id, "text": o.text, "votes": o.raspunsuri.count()} for o in s.optiuni.all()],
    }
