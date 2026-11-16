"""Modele: Bugetul evenimentului."""
from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Sum
from django.db.models.functions import Coalesce

from core.stocare import ZONA_PRIVATA

from .invitatie import Invitatie


class BudgetCategory(models.Model):
    event = models.ForeignKey(Invitatie, on_delete=models.CASCADE, related_name="budget_categories")
    name = models.CharField(max_length=255)
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True, blank=True, null=True)
    updated_at = models.DateTimeField(auto_now=True, blank=True, null=True)

    class Meta:
        ordering = ["order", "name"]

    def __str__(self):
        return f"{self.event_id} - {self.name}"

    @property
    def estimated_total(self):
        return self.items.aggregate(
            total=Coalesce(Sum("estimated_amount"), Decimal("0.00"))
        )["total"]

    @property
    def actual_total(self):
        return self.items.aggregate(
            total=Coalesce(Sum("actual_amount"), Decimal("0.00"))
        )["total"]

    @property
    def over_under_total(self):
        return self.estimated_total - self.actual_total


class Vendor(models.Model):
    event = models.ForeignKey(Invitatie, on_delete=models.CASCADE, related_name="vendors")
    name = models.CharField(max_length=255)
    email = models.EmailField(blank=True, default="")
    phone = models.CharField(max_length=64, blank=True, default="")
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class BudgetItem(models.Model):
    STATUS_UNPAID = "UNPAID"
    STATUS_PAID = "PAID"
    STATUS_PARTIAL = "PARTIAL"
    STATUS_CHOICES = [
        (STATUS_UNPAID, "Unpaid"),
        (STATUS_PARTIAL, "Partial"),
        (STATUS_PAID, "Paid"),
    ]

    category = models.ForeignKey(
        BudgetCategory, on_delete=models.CASCADE, related_name="items"
    )
    title = models.CharField(max_length=255)
    estimated_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
    )
    actual_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
    )
    vendor = models.CharField(max_length=255, blank=True, default="")
    vendor_ref = models.ForeignKey(
        Vendor,
        on_delete=models.SET_NULL,
        related_name="budget_items",
        blank=True,
        null=True,
    )
    status = models.CharField(
        max_length=12, choices=STATUS_CHOICES, default=STATUS_UNPAID
    )
    due_date = models.DateField(blank=True, null=True)
    attachment = models.FileField(storage=ZONA_PRIVATA, upload_to="budget/receipts/", blank=True, null=True)
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.category_id} - {self.title}"

    @property
    def over_under(self):
        return (self.estimated_amount or Decimal("0.00")) - (
            self.actual_amount or Decimal("0.00")
        )
