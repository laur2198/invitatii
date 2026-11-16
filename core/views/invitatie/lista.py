"""Lista invitațiilor organizatorului și hub-ul unei invitații."""
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, render

from core.services.acces import _get_accessible_events
from core.services.pachete import drepturi


@login_required
def invitatiile_mele(request):
    """List logged-in user's invitations with filters and basic KPIs."""
    from django.conf import settings as _settings
    from django.core.paginator import Paginator
    from django.db.models import Case, IntegerField, Q, Sum, When

    PAGE_SIZE = getattr(_settings, "INVITATII_PAGE_SIZE", 12)

    qs = (
        _get_accessible_events(request.user)
        .select_related("owner")
        .annotate(
            confirmed_people=Sum(
                Case(
                    When(
                        raspunsuri__confirmare=True,
                        then="raspunsuri__numar_persoane",
                    ),
                    default=0,
                    output_field=IntegerField(),
                )
            )
        )
    )

    q = (request.GET.get("q") or "").strip()
    if q:
        qs = qs.filter(
            Q(prenume_mireasa__icontains=q)
            | Q(prenume_mire__icontains=q)
            | Q(nume_mireasa__icontains=q)
            | Q(nume_mire__icontains=q)
            | Q(link_personalizat__icontains=q)
            | Q(oras__icontains=q)
        )

    status = (request.GET.get("status") or "").strip()
    if status == "live":  # publicată (S7), nu „RSVP activ”
        qs = qs.filter(publicata_la__isnull=False)
    elif status == "draft":
        qs = qs.filter(publicata_la__isnull=True)

    sort = (request.GET.get("sort") or "").strip() or "-created_at"
    if sort not in {"-created_at", "data_nunti", "-confirmed_people"}:
        sort = "-created_at"
    qs = qs.order_by(sort)

    paginator = Paginator(qs, PAGE_SIZE)
    try:
        page_number = int(request.GET.get("page", 1))
    except (ValueError, TypeError):
        page_number = 1
    page_obj = paginator.get_page(page_number)

    return render(
        request,
        "utilizator/invitatiile_mele.html",
        {
            "page_obj": page_obj,
            "is_paginated": paginator.num_pages > 1,
            "sidebar_active": "invitatiile_mele",
        },
    )


@login_required
def invitatie_hub(request, pk):
    """Per-invitation management hub — all tools scoped to one event."""
    from django.db.models import Case, IntegerField, Sum, When

    accessible = _get_accessible_events(request.user)
    inv = get_object_or_404(accessible, pk=pk)

    confirmed = inv.raspunsuri.filter(confirmare=True).aggregate(
        total=Sum(
            Case(
                When(confirmare=True, then="numar_persoane"),
                default=0,
                output_field=IntegerField(),
            )
        )
    )["total"] or 0

    refused = inv.raspunsuri.filter(confirmare=False).count()
    pending = inv.raspunsuri.filter(confirmare__isnull=True).count()

    slug = inv.link_personalizat or str(inv.id)
    public_url = f"/inv/{slug}/"

    return render(request, "utilizator/invitatie_hub.html", {
        "inv": inv,
        "confirmed": confirmed,
        "refused": refused,
        "pending": pending,
        "public_url": public_url,
        "inv_id": str(inv.id),
        "drepturi": drepturi(inv),
        "sidebar_active": "invitatiile_mele",
    })
