from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from core.models import BudgetCategory, BudgetItem, Invitatie


class BudgetViewsTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="owner", password="pass12345")
        self.other_user = User.objects.create_user(
            username="other", password="pass12345"
        )
        self.invitation = Invitatie.objects.create(owner=self.user)
        # Celălalt user are propria invitație: fără ea, ar fi trimis la onboarding (S4) înainte de verificarea
        # de acces, iar testul n-ar mai verifica izolarea.
        Invitatie.objects.create(owner=self.other_user)

    def test_owner_can_access(self):
        self.client.login(username="owner", password="pass12345")
        response = self.client.get(reverse("budget_summary"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            BudgetCategory.objects.filter(event=self.invitation).count(), 10
        )

    def test_other_user_cannot_access(self):
        category = BudgetCategory.objects.create(event=self.invitation, name="Test", order=1)
        self.client.login(username="other", password="pass12345")
        response = self.client.get(
            reverse("budget_category_detail", kwargs={"category_id": category.id})
        )
        self.assertEqual(response.status_code, 404)

    def test_totals_calculation(self):
        category = BudgetCategory.objects.create(event=self.invitation, name="Test", order=1)
        BudgetItem.objects.create(
            category=category,
            title="Item 1",
            estimated_amount=Decimal("200.00"),
            actual_amount=Decimal("150.00"),
        )
        BudgetItem.objects.create(
            category=category,
            title="Item 2",
            estimated_amount=Decimal("50.00"),
            actual_amount=Decimal("60.00"),
        )

        self.client.login(username="owner", password="pass12345")
        response = self.client.get(reverse("budget_summary"))
        self.assertEqual(response.status_code, 200)
        overall = response.context["overall"]
        self.assertEqual(overall["estimated"], Decimal("250.00"))
        self.assertEqual(overall["actual"], Decimal("210.00"))
        self.assertEqual(overall["over_under"], Decimal("40.00"))
