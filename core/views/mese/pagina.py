"""Planul de mese: pagina și API-ul de salvare. Un plan per invitație (B86), logica în services/mese.py."""
import json

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_http_methods

from core.models import Invitatie
from core.services import mese
from core.services.acces import _get_accessible_events, user_can_access_event
from core.services.mese import _compute_seating_summary
from core.services.parametri import uuid_valid

MESAJ_CONFLICT = "Planul a fost modificat între timp de altcineva. Reîncărcați pagina ca să vedeți ultima versiune."


def _invitatia_aleasa(request):
    invitatii = list(_get_accessible_events(request.user).order_by("created_at"))
    dupa_id = {str(inv.id): inv for inv in invitatii}
    curenta = dupa_id.get(request.GET.get("inv") or "") or (invitatii[0] if invitatii else None)
    return curenta, [{"id": str(inv.id), "label": str(inv)} for inv in invitatii]


@login_required
def organizare_mese_viewer(request):
    curenta, disponibile = _invitatia_aleasa(request)
    if not curenta:
        return render(request, "utilizator/organizare_mese.html", {
            "sidebar_active": "organizare_mese", "initial_state_data": dict(mese.PLAN_GOL),
            "summary": _compute_seating_summary({}), "available_invitations": [], "current_invitation": None,
            "current_invitation_id": "", "has_invitation": False, "plan_versiune": 0, "poate_edita": False,
        })
    plan, _ = mese.plan_pentru(curenta)
    data = mese.sincronizeaza(plan, mese.invitati_confirmati(curenta))
    return render(request, "utilizator/organizare_mese.html", {
        "sidebar_active": "organizare_mese",
        "initial_state_data": data,
        "summary": _compute_seating_summary(data),
        "available_invitations": disponibile,
        "current_invitation": curenta,
        "current_invitation_id": str(curenta.id),
        "has_invitation": True,
        "sidebar_active_invitation_id": str(curenta.id),
        "plan_versiune": plan.versiune,
        "poate_edita": mese.poate_edita(request.user, curenta),
    })


def _invitatia_din_api(request):
    invitatie_id = uuid_valid(request.GET.get("inv") or request.POST.get("inv"))
    if not invitatie_id:  # B86: fără invitație nu mai există plan „orfan”
        return None
    invitatie = Invitatie.objects.filter(id=invitatie_id).first()
    if invitatie is None or not user_can_access_event(request.user, invitatie):
        return None
    return invitatie


@login_required
@require_http_methods(["GET", "POST"])
def organizare_mese_api(request):
    invitatie = _invitatia_din_api(request)
    if invitatie is None:
        return JsonResponse({"error": "Invitația nu a fost găsită"}, status=404)
    plan, _ = mese.plan_pentru(invitatie)
    if request.method == "GET":
        data = plan.data or dict(mese.PLAN_GOL)
        return JsonResponse({"data": data, "versiune": plan.versiune, "summary": _compute_seating_summary(data)})

    if not mese.poate_edita(request.user, invitatie):  # ex. fotograful / vizualizatorul: doar citire
        return JsonResponse({"error": "Nu aveți dreptul să modificați planul de mese."}, status=403)
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"error": "Invalid JSON payload"}, status=400)
    data = payload.get("data")
    if not isinstance(data, dict):
        return JsonResponse({"error": "Invalid data format"}, status=400)
    try:
        mese.salveaza(plan, data, request.user, payload.get("versiune"))
    except mese.ConflictVersiune:
        return JsonResponse({"error": MESAJ_CONFLICT, "versiune": plan.versiune}, status=409)
    return JsonResponse({"ok": True, "versiune": plan.versiune, "summary": _compute_seating_summary(data)})
