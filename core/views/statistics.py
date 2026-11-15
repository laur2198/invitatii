"""
Invitation analytics / statistics view.
"""
import json
from datetime import date, timedelta

from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.db.models.functions import TruncDate
from django.http import Http404
from django.shortcuts import get_object_or_404, render
from django.utils import timezone

from core.models import Invitatie, InvitatieView

from core.services.acces import _get_accessible_events


@login_required
def invitatie_statistici(request, pk):
    # ── Permission ─────────────────────────────────────────────────────────────
    accessible_ids = _get_accessible_events(request.user).values_list("id", flat=True)
    inv = get_object_or_404(Invitatie, pk=pk)
    if inv.id not in accessible_ids:
        raise Http404

    # ── Period parsing ─────────────────────────────────────────────────────────
    period = request.GET.get("period", "7")
    today = timezone.now().date()
    date_start = date_end = today
    error_custom = False

    if period == "custom":
        try:
            date_start = date.fromisoformat(request.GET.get("start", ""))
            date_end   = date.fromisoformat(request.GET.get("end", ""))
            if date_start > date_end:
                date_start, date_end = date_end, date_start
        except ValueError:
            error_custom = True
            period = "7"

    if period != "custom":
        days = int(period) if period in ("7", "14", "30") else 7
        date_start = today - timedelta(days=days - 1)
        date_end   = today

    delta_days = max((date_end - date_start).days + 1, 1)

    # ── Previous period (same length) for trend ────────────────────────────────
    prev_end   = date_start - timedelta(days=1)
    prev_start = prev_end   - timedelta(days=delta_days - 1)

    qs        = InvitatieView.objects.filter(invitatie=inv)
    qs_period = qs.filter(created_at__date__gte=date_start, created_at__date__lte=date_end)
    qs_prev   = qs.filter(created_at__date__gte=prev_start, created_at__date__lte=prev_end)

    total_views     = qs_period.count()
    prev_total      = qs_prev.count()
    trend           = total_views - prev_total
    unique_visitors = qs_period.values("ip_hash").distinct().count()
    avg_per_day     = round(total_views / delta_days, 1)

    # ── Daily chart data ───────────────────────────────────────────────────────
    daily_qs = (
        qs_period
        .annotate(day=TruncDate("created_at"))
        .values("day")
        .annotate(count=Count("id"))
        .order_by("day")
    )
    daily_map = {row["day"]: row["count"] for row in daily_qs}

    chart_labels, chart_data = [], []
    cur = date_start
    while cur <= date_end:
        chart_labels.append(cur.strftime("%d %b"))
        chart_data.append(daily_map.get(cur, 0))
        cur += timedelta(days=1)

    # ── Device breakdown ───────────────────────────────────────────────────────
    device_qs = (
        qs_period
        .values("device")
        .annotate(count=Count("id"))
    )
    devices_raw = {row["device"]: row["count"] for row in device_qs}
    devices = {
        "mobile":  devices_raw.get("mobile",  0),
        "tablet":  devices_raw.get("tablet",  0),
        "desktop": devices_raw.get("desktop", 0),
    }

    # ── Hourly heatmap (0-23) ──────────────────────────────────────────────────
    from django.db.models.functions import ExtractHour
    hourly_qs = (
        qs_period
        .annotate(hour=ExtractHour("created_at"))
        .values("hour")
        .annotate(count=Count("id"))
    )
    hourly_map = {row["hour"]: row["count"] for row in hourly_qs}
    hourly_data = [hourly_map.get(h, 0) for h in range(24)]

    return render(request, "utilizator/statistici_invitatie.html", {
        "sidebar_active": "invitatii",
        "inv":             inv,
        "period":          period,
        "date_start":      date_start,
        "date_end":        date_end,
        "error_custom":    error_custom,
        # KPIs
        "total_views":     total_views,
        "prev_total":      prev_total,
        "trend":           trend,
        "unique_visitors": unique_visitors,
        "avg_per_day":     avg_per_day,
        "total_all_time":  qs.count(),
        # Chart
        "chart_labels_json": json.dumps(chart_labels),
        "chart_data_json":   json.dumps(chart_data),
        "hourly_data_json":  json.dumps(hourly_data),
        # Devices
        "devices": devices,
    })
