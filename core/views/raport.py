"""
8.2 Raport post-eveniment — agregare completă a datelor evenimentului.
"""
from datetime import date
from decimal import Decimal

from django.contrib.auth.decorators import login_required
from django.db.models import Count, Sum
from django.db.models.functions import Coalesce
from django.shortcuts import render
from django.utils import timezone

from core.models import (
    BudgetCategory,
    ChecklistTask,
    GalleryMedia,
    GuestbookMessage,
    InvitatieView,
    MelodieSugerate,
    MomentEveniment,
    ProdusWishlist,
    Raspunsuri,
)
from core.services.acces import _get_selected_event


@login_required
def raport_eveniment(request):
    invitation, accessible_events, ok = _get_selected_event(request)
    if not ok or not invitation:
        from django.shortcuts import redirect
        return redirect("/dashboard/")

    # ── RSVP ──────────────────────────────────────────────────────────────────
    rsvp_qs      = Raspunsuri.objects.filter(invitatie=invitation)
    confirmed_qs = rsvp_qs.filter(confirmare=True)
    prezenti_qs  = confirmed_qs.filter(is_present=True)

    total_rsvp  = rsvp_qs.count()
    confirmed   = confirmed_qs.count()
    prezenti    = prezenti_qs.count()
    rata_prezenta = round(prezenti * 100 / confirmed) if confirmed else 0

    # Confirmed people (counting +1 per family)
    confirmed_persons = confirmed_qs.aggregate(
        total=Coalesce(Sum("numar_persoane"), 0)
    )["total"]

    # Meniu breakdown
    meniu_data = (
        confirmed_qs.values("meniu")
        .annotate(cnt=Count("id"))
        .order_by("-cnt")
    )
    MENIU_LABELS = {
        "standard": "Standard", "vegetarian": "Vegetarian",
        "vegan": "Vegan", "fara_gluten": "Fără gluten", "": "Standard",
    }
    meniu_breakdown = [(MENIU_LABELS.get(r["meniu"], r["meniu"] or "Standard"), r["cnt"]) for r in meniu_data]

    # ── GALERIE ───────────────────────────────────────────────────────────────
    photos     = GalleryMedia.objects.filter(invitation=invitation, media_type="photo").count()
    videos     = GalleryMedia.objects.filter(invitation=invitation, media_type="video").count()
    guestbook  = GuestbookMessage.objects.filter(invitation=invitation).count()

    # ── BUGET ─────────────────────────────────────────────────────────────────
    cats          = BudgetCategory.objects.filter(event=invitation).prefetch_related("items")
    budget_planificat = sum(c.estimated_total for c in cats) or Decimal("0")
    budget_cheltuit   = sum(c.actual_total    for c in cats) or Decimal("0")
    sold              = budget_planificat - budget_cheltuit
    budget_rows       = [(c.name, c.estimated_total, c.actual_total) for c in cats]

    # ── VIEWS ─────────────────────────────────────────────────────────────────
    total_views  = InvitatieView.objects.filter(invitatie=invitation).count()
    unique_views = InvitatieView.objects.filter(invitatie=invitation).values("ip_hash").distinct().count()

    # ── MELODII ───────────────────────────────────────────────────────────────
    top_melodii = MelodieSugerate.objects.filter(invitation=invitation).order_by("-votes")[:5]

    # ── CHECKLIST ─────────────────────────────────────────────────────────────
    tasks_total = ChecklistTask.objects.filter(invitation=invitation).count()
    tasks_done  = ChecklistTask.objects.filter(invitation=invitation, completed=True).count()

    # ── TIMELINE ──────────────────────────────────────────────────────────────
    momente = MomentEveniment.objects.filter(invitation=invitation).order_by("ora")

    # ── WISHLIST ──────────────────────────────────────────────────────────────
    wishlist_total   = ProdusWishlist.objects.filter(invitation=invitation).count()
    wishlist_rezervat = ProdusWishlist.objects.filter(invitation=invitation, rezervat=True).count()

    # ── Is post-event? ────────────────────────────────────────────────────────
    today = timezone.now().date()
    event_date = invitation.data_nunti
    is_post_event = bool(event_date and event_date < today)

    return render(request, "utilizator/raport_eveniment.html", {
        "invitation": invitation,
        "accessible_events": accessible_events,
        "is_post_event": is_post_event,
        "event_date": event_date,
        "today": today,
        # RSVP
        "total_rsvp": total_rsvp,
        "confirmed": confirmed,
        "confirmed_persons": confirmed_persons,
        "prezenti": prezenti,
        "rata_prezenta": rata_prezenta,
        "meniu_breakdown": meniu_breakdown,
        # Galerie
        "photos": photos,
        "videos": videos,
        "guestbook": guestbook,
        # Buget
        "budget_planificat": budget_planificat,
        "budget_cheltuit": budget_cheltuit,
        "sold": sold,
        "budget_rows": budget_rows,
        # Views
        "total_views": total_views,
        "unique_views": unique_views,
        # Melodii
        "top_melodii": top_melodii,
        # Checklist
        "tasks_total": tasks_total,
        "tasks_done": tasks_done,
        # Timeline
        "momente": momente,
        # Wishlist
        "wishlist_total": wishlist_total,
        "wishlist_rezervat": wishlist_rezervat,
    })
