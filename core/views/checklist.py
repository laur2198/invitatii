"""
Faza 5.3 — Checklist organizare eveniment.
Pattern: ?inv=<uuid> pentru selectarea invitației (consistent cu restul dashboard-ului).
"""
import json
from datetime import date

from django.contrib.auth.decorators import login_required
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST

from core.models import ChecklistTask
from core.services.acces import _get_accessible_events, _get_selected_event
from core.services.parametri import uuid_valid

# Taskuri sugerate: (luni_inainte, titlu)
SUGGESTED_TASKS = [
    (12, "Alege data evenimentului și stabilește bugetul total"),
    (12, "Rezervă sala / locația evenimentului"),
    (10, "Contractează fotograful și videograful"),
    (10, "Contactează DJ-ul sau formația muzicală"),
    (9,  "Alege rochia de mireasă / costumul"),
    (8,  "Trimite save-the-date-urile"),
    (6,  "Creează și trimite invitațiile digitale"),
    (6,  "Planifică luna de miere"),
    (5,  "Alege tortul și confirmă cu cofetăria"),
    (5,  "Contactează floristul pentru decorațiuni"),
    (4,  "Confirmă meniul cu restaurantul"),
    (3,  "Finalizează planul meselor"),
    (2,  "Confirmă logistica cu toți furnizorii"),
    (1,  "Efectuează probele vestimentare finale"),
    (1,  "Pregătește plicurile și cărțile de vizită pentru nași"),
    (0,  "Verifică detaliile de ultimă oră"),
]


@login_required
def checklist_viewer(request):
    inv, accessible, found = _get_selected_event(request)
    if not found or not inv:
        raise Http404

    tasks = ChecklistTask.objects.filter(invitation=inv)
    total = tasks.count()
    done  = tasks.filter(completed=True).count()
    percent = int(done / total * 100) if total else 0

    return render(request, "utilizator/checklist.html", {
        "invitation": inv,
        "available_invitations": accessible,
        "tasks": tasks,
        "total": total,
        "done": done,
        "percent": percent,
        "today": date.today(),
        "current": "checklist",
    })


def _get_inv_from_request(request):
    """Extrage invitația din JSON body (câmpul 'inv') sau query param."""
    try:
        data = json.loads(request.body)
        inv_id = data.get("inv") or ""
    except (json.JSONDecodeError, AttributeError):
        data = {}
        inv_id = request.GET.get("inv") or request.POST.get("inv") or ""

    inv_id = uuid_valid(inv_id)
    if not inv_id:
        return None, data

    accessible = _get_accessible_events(request.user)
    inv = accessible.filter(id=inv_id).first()
    return inv, data


@login_required
@require_POST
def checklist_task_create(request):
    inv, data = _get_inv_from_request(request)
    if not inv:
        return JsonResponse({"error": "Invitație invalidă"}, status=400)

    titlu = (data.get("titlu") or "").strip()
    if not titlu:
        return JsonResponse({"error": "Titlul este obligatoriu"}, status=400)

    deadline_raw = data.get("deadline")
    deadline = None
    if deadline_raw:
        try:
            from datetime import datetime
            deadline = datetime.strptime(deadline_raw, "%Y-%m-%d").date()
        except ValueError:
            pass

    assignee_name = (data.get("assignee_name") or "").strip()
    last_order = (ChecklistTask.objects.filter(invitation=inv).order_by("-order")
                  .values_list("order", flat=True).first() or 0)
    task = ChecklistTask.objects.create(
        invitation=inv,
        titlu=titlu,
        deadline=deadline,
        assignee_name=assignee_name,
        order=last_order + 1,
    )
    return JsonResponse(_serialize_task(task), status=201)


@login_required
@require_http_methods(["POST", "DELETE"])
def checklist_task_edit(request, task_id):
    task = get_object_or_404(ChecklistTask, id=task_id)
    accessible = _get_accessible_events(request.user)
    if not accessible.filter(id=task.invitation_id).exists():
        return JsonResponse({"error": "Acces interzis"}, status=403)

    if request.method == "DELETE":
        task.delete()
        return JsonResponse({"ok": True})

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Date invalide"}, status=400)

    if "titlu" in data:
        task.titlu = data["titlu"].strip() or task.titlu
    if "deadline" in data:
        raw = data["deadline"]
        if raw:
            try:
                from datetime import datetime
                task.deadline = datetime.strptime(raw, "%Y-%m-%d").date()
            except ValueError:
                task.deadline = None
        else:
            task.deadline = None
    was_completed = task.completed
    if "completed" in data:
        task.completed = bool(data["completed"])
        task.completed_at = timezone.now() if task.completed else None
    if "assignee_name" in data:
        task.assignee_name = (data["assignee_name"] or "").strip()
    task.save()
    if not was_completed and task.completed:
        from core.models import ActivityLog
        from core.services.activitate import log_activity
        log_activity(task.invitation, request.user, ActivityLog.ACTION_CHECKLIST_DONE, task.titlu)
    return JsonResponse(_serialize_task(task))


@login_required
@require_POST
def checklist_generate_suggestions(request):
    inv, data = _get_inv_from_request(request)
    if not inv:
        return JsonResponse({"error": "Invitație invalidă"}, status=400)

    if not inv.data_nunti:
        return JsonResponse({"error": "Setează mai întâi data evenimentului"}, status=400)

    created = []
    existing_titles = set(ChecklistTask.objects.filter(invitation=inv).values_list("titlu", flat=True))
    last_order = (ChecklistTask.objects.filter(invitation=inv).order_by("-order")
                  .values_list("order", flat=True).first() or 0)

    try:
        from dateutil.relativedelta import relativedelta
        has_dateutil = True
    except ImportError:
        has_dateutil = False

    for i, (months_before, titlu) in enumerate(SUGGESTED_TASKS):
        if titlu in existing_titles:
            continue
        deadline = None
        if has_dateutil:
            deadline = inv.data_nunti - relativedelta(months=months_before)
        task = ChecklistTask.objects.create(
            invitation=inv,
            titlu=titlu,
            deadline=deadline,
            order=last_order + i + 1,
        )
        created.append(_serialize_task(task))

    return JsonResponse({"created": len(created), "tasks": created})


@login_required
@require_POST
def checklist_reorder(request):
    inv, data = _get_inv_from_request(request)
    if not inv:
        return JsonResponse({"error": "Invitație invalidă"}, status=400)

    order_list = data.get("order", [])
    task_ids = set(ChecklistTask.objects.filter(invitation=inv).values_list("id", flat=True))
    for i, tid in enumerate(order_list):
        if tid in task_ids:
            ChecklistTask.objects.filter(id=tid).update(order=i)

    return JsonResponse({"ok": True})


def _serialize_task(task):
    return {
        "id": task.id,
        "titlu": task.titlu,
        "deadline": task.deadline.isoformat() if task.deadline else None,
        "completed": task.completed,
        "completed_at": task.completed_at.isoformat() if task.completed_at else None,
        "order": task.order,
        "assignee_name": task.assignee_name or "",
    }
