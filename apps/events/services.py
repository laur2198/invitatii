from django.db.models import Count, Sum, Case, When, IntegerField
from django.db.models.functions import Coalesce
from django.utils import timezone
from datetime import timedelta
from apps.events.models import Invitatie
from apps.guests.models import Raspunsuri

class DashboardService:
    @staticmethod
    def get_user_stats(user):
        """Calculează KPI-urile pentru Dashboard."""
        invitatii = Invitatie.objects.filter(owner=user)
        raspunsuri_qs = Raspunsuri.objects.filter(invitatie__owner=user)

        stats = raspunsuri_qs.aggregate(
            confirmed=Coalesce(Sum(Case(When(confirmare=True, then="numar_persoane"), default=0, output_field=IntegerField())), 0),
            declined=Coalesce(Sum(Case(When(confirmare=False, then="numar_persoane"), default=0, output_field=IntegerField())), 0),
        )

        # Trend (Ultimele 7 zile)
        last_7 = timezone.now() - timedelta(days=7)
        confirmed_last_7 = raspunsuri_qs.filter(confirmare=True, created_at__gte=last_7).count()

        return {
            "active_invites": invitatii.filter(rsvp_activ=True).count(),
            "total_invites": invitatii.count(),
            "confirmed_people": stats["confirmed"],
            "declined_people": stats["declined"],
            "occupancy_pct": 0, # Poti implementa logica de capacitate daca ai nevoie
            "trend_confirmed": confirmed_last_7,
        }