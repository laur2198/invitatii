"""
8.1 Comprehensive statistics dashboard — per invitation.
"""
import json
from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.db.models import Count, Sum
from django.db.models.functions import Coalesce, TruncDate
from django.shortcuts import render
from django.utils import timezone

from core.models import (
    BudgetCategory,
    ChecklistTask,
    GalleryMedia,
    GrupInvitati,
    InvitatieView,
    Raspunsuri,
)
from core.services.acces import _get_selected_event


@login_required
def stats_dashboard(request):
    invitation, accessible_events, ok = _get_selected_event(request)
    if not ok or not invitation:
        from django.shortcuts import redirect
        return redirect("/dashboard/")

    # ── RSVP ──────────────────────────────────────────────────────────────────
    rsvp_qs = Raspunsuri.objects.filter(invitatie=invitation)
    confirmed_qs = rsvp_qs.filter(confirmare=True)
    declined_qs  = rsvp_qs.filter(confirmare=False, raspuns="nu")
    maybe_qs     = rsvp_qs.filter(raspuns="poate")

    total_rsvp  = rsvp_qs.count()
    confirmed   = confirmed_qs.count()
    declined    = declined_qs.count()
    maybe       = maybe_qs.count()
    no_answer   = max(total_rsvp - confirmed - declined - maybe, 0)

    confirmed_pct = round(confirmed * 100 / total_rsvp) if total_rsvp else 0

    # Meniu distribution
    meniu_data = (
        confirmed_qs.values("meniu")
        .annotate(cnt=Count("id"))
        .order_by("-cnt")
    )
    MENIU_LABELS = {
        "standard": "Standard", "vegetarian": "Vegetarian",
        "vegan": "Vegan", "fara_gluten": "Fără gluten", "": "Standard",
    }
    meniu_labels = [MENIU_LABELS.get(r["meniu"], r["meniu"] or "Standard") for r in meniu_data]
    meniu_values = [r["cnt"] for r in meniu_data]

    # Per grup
    grupuri = GrupInvitati.objects.filter(invitatie=invitation).prefetch_related("membri")
    grup_labels, grup_confirmed, grup_total = [], [], []
    for g in grupuri:
        total_g    = g.membri.count()
        confirmed_g = g.membri.filter(confirmare=True).count()
        grup_labels.append(g.nume)
        grup_confirmed.append(confirmed_g)
        grup_total.append(total_g)

    # Confirmari per zi (last 30 days)
    cutoff = timezone.now() - timedelta(days=29)
    daily_rsvp = (
        confirmed_qs.filter(created_at__gte=cutoff)
        .annotate(day=TruncDate("created_at"))
        .values("day")
        .annotate(cnt=Count("id"))
        .order_by("day")
    )
    daily_map = {r["day"]: r["cnt"] for r in daily_rsvp}
    today = timezone.now().date()
    rsvp_chart_labels, rsvp_chart_data = [], []
    for i in range(29, -1, -1):
        d = today - timedelta(days=i)
        rsvp_chart_labels.append(d.strftime("%d %b"))
        rsvp_chart_data.append(daily_map.get(d, 0))

    # ── VIEWS ─────────────────────────────────────────────────────────────────
    views_qs = InvitatieView.objects.filter(invitatie=invitation)
    total_views   = views_qs.count()
    unique_views  = views_qs.values("ip_hash").distinct().count()

    daily_views = (
        views_qs.filter(created_at__gte=cutoff)
        .annotate(day=TruncDate("created_at"))
        .values("day")
        .annotate(cnt=Count("id"))
        .order_by("day")
    )
    views_map = {r["day"]: r["cnt"] for r in daily_views}
    views_chart_labels, views_chart_data = [], []
    for i in range(29, -1, -1):
        d = today - timedelta(days=i)
        views_chart_labels.append(d.strftime("%d %b"))
        views_chart_data.append(views_map.get(d, 0))

    # Device breakdown
    device_qs = views_qs.values("device").annotate(cnt=Count("id"))
    devices = {r["device"]: r["cnt"] for r in device_qs}
    mobile_pct  = round(devices.get("mobile",  0) * 100 / total_views) if total_views else 0
    desktop_pct = round(devices.get("desktop", 0) * 100 / total_views) if total_views else 0
    tablet_pct  = 100 - mobile_pct - desktop_pct if total_views else 0

    # ── BUDGET ────────────────────────────────────────────────────────────────
    from decimal import Decimal
    cats = BudgetCategory.objects.filter(event=invitation).prefetch_related("items")
    budget_planned = sum(c.estimated_total for c in cats) or Decimal("0")
    budget_spent   = sum(c.actual_total    for c in cats) or Decimal("0")
    budget_pct     = round(float(budget_spent) * 100 / float(budget_planned)) if budget_planned else 0
    budget_remaining = budget_planned - budget_spent

    budget_cat_labels = [c.name for c in cats]
    budget_cat_values = [float(c.estimated_total) for c in cats]

    # ── CHECKLIST ─────────────────────────────────────────────────────────────
    checklist_qs   = ChecklistTask.objects.filter(invitation=invitation)
    tasks_total    = checklist_qs.count()
    tasks_done     = checklist_qs.filter(completed=True).count()
    tasks_pct      = round(tasks_done * 100 / tasks_total) if tasks_total else 0

    # ── GALLERY ───────────────────────────────────────────────────────────────
    gallery_photos = GalleryMedia.objects.filter(invitation=invitation, media_type="photo").count()
    gallery_videos = GalleryMedia.objects.filter(invitation=invitation, media_type="video").count()

    return render(request, "utilizator/stats_dashboard.html", {
        "invitation": invitation,
        "accessible_events": accessible_events,
        # RSVP
        "total_rsvp": total_rsvp,
        "confirmed": confirmed,
        "declined": declined,
        "maybe": maybe,
        "no_answer": no_answer,
        "confirmed_pct": confirmed_pct,
        "rsvp_donut_labels": json.dumps(["Confirmați", "Refuzați", "Poate", "Fără răspuns"]),
        "rsvp_donut_data":   json.dumps([confirmed, declined, maybe, no_answer]),
        "meniu_labels":  json.dumps(meniu_labels),
        "meniu_values":  json.dumps(meniu_values),
        "grup_labels":    json.dumps(grup_labels),
        "grup_confirmed": json.dumps(grup_confirmed),
        "grup_total":     json.dumps(grup_total),
        "rsvp_chart_labels": json.dumps(rsvp_chart_labels),
        "rsvp_chart_data":   json.dumps(rsvp_chart_data),
        # Views
        "total_views": total_views,
        "unique_views": unique_views,
        "mobile_pct": mobile_pct,
        "desktop_pct": desktop_pct,
        "tablet_pct": tablet_pct,
        "views_chart_labels": json.dumps(views_chart_labels),
        "views_chart_data":   json.dumps(views_chart_data),
        # Budget
        "budget_planned": budget_planned,
        "budget_spent":   budget_spent,
        "budget_remaining": budget_remaining,
        "budget_pct": budget_pct,
        "budget_cat_labels": json.dumps(budget_cat_labels),
        "budget_cat_values": json.dumps(budget_cat_values),
        # Checklist
        "tasks_total": tasks_total,
        "tasks_done":  tasks_done,
        "tasks_pct":   tasks_pct,
        # Gallery
        "gallery_photos": gallery_photos,
        "gallery_videos": gallery_videos,
    })
