from decimal import Decimal
from django.db.models import Sum, F
from django.db.models.functions import Coalesce
from .models import BudgetCategory, BudgetItem

class BudgetService:
    @staticmethod
    def ensure_default_categories(invitation):
        if BudgetCategory.objects.filter(event=invitation).exists():
            return
        names = ["Recepție", "Ținute", "Foto-Video", "Muzică", "Decor", "Altele"]
        BudgetCategory.objects.bulk_create([
            BudgetCategory(event=invitation, name=n, order=i) for i, n in enumerate(names)
        ])

    @staticmethod
    def get_summary(invitation):
        stats = BudgetItem.objects.filter(category__event=invitation).aggregate(
            est=Coalesce(Sum("estimated_amount"), Decimal("0.00")),
            act=Coalesce(Sum("actual_amount"), Decimal("0.00")),
        )
        return {
            "estimated": stats['est'],
            "actual": stats['act'],
            "diff": stats['est'] - stats['act']
        }

    @staticmethod
    def get_categories(invitation):
        return BudgetCategory.objects.filter(event=invitation).annotate(
            est_sum=Coalesce(Sum("items__estimated_amount"), Decimal("0")),
            act_sum=Coalesce(Sum("items__actual_amount"), Decimal("0")),
            diff=F("est_sum") - F("act_sum")
        ).order_by("order")