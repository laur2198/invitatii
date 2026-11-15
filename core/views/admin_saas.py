"""
SaaS Admin view — staff only.
"""
from datetime import timedelta
from decimal import Decimal

from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Count, Q, Sum
from django.db.models.functions import Coalesce
from django.shortcuts import render
from django.utils import timezone

from core.models import Invitatie, Plan, Purchase, Raspunsuri


@staff_member_required
def saas_admin(request):
    from django.contrib.auth import get_user_model
    User = get_user_model()

    now = timezone.now()
    last_30 = now - timedelta(days=30)
    last_7  = now - timedelta(days=7)

    total_users    = User.objects.count()
    new_users_30   = User.objects.filter(date_joined__gte=last_30).count()
    new_users_7    = User.objects.filter(date_joined__gte=last_7).count()
    total_events   = Invitatie.objects.count()
    total_rsvp     = Raspunsuri.objects.count()

    total_revenue  = Purchase.objects.filter(status=Purchase.STATUS_PAID).aggregate(
        total=Coalesce(Sum("amount"), Decimal("0.00"))
    )["total"]
    revenue_30     = Purchase.objects.filter(
        status=Purchase.STATUS_PAID, paid_at__gte=last_30
    ).aggregate(total=Coalesce(Sum("amount"), Decimal("0.00")))["total"]

    recent_purchases = Purchase.objects.filter(
        status=Purchase.STATUS_PAID
    ).select_related("user", "plan").order_by("-paid_at")[:20]

    recent_users = User.objects.order_by("-date_joined")[:20]

    plan_stats = Plan.objects.annotate(
        purchases_count=Count("purchases", filter=Q(purchases__status=Purchase.STATUS_PAID))
    ).order_by("-purchases_count")

    return render(request, "admin_saas/dashboard.html", {
        "total_users": total_users,
        "new_users_30": new_users_30,
        "new_users_7": new_users_7,
        "total_events": total_events,
        "total_rsvp": total_rsvp,
        "total_revenue": total_revenue,
        "revenue_30": revenue_30,
        "recent_purchases": recent_purchases,
        "recent_users": recent_users,
        "plan_stats": plan_stats,
    })
