"""Formulare: Bugetul."""
from django import forms
from datetime import date
from core.models import BudgetCategory, BudgetItem, Invitatie, Vendor


class BudgetItemForm(forms.ModelForm):
    vendor_ref = forms.ModelChoiceField(
        queryset=Vendor.objects.none(),
        required=False,
        empty_label="Select a vendor",
    )

    class Meta:
        model = BudgetItem
        fields = (
            "title",
            "estimated_amount",
            "actual_amount",
            "status",
            "due_date",
            "vendor_ref",
            "vendor",
            "attachment",
            "notes",
        )
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "Ex: Fotograf"}),
            "estimated_amount": forms.NumberInput(attrs={"min": "0", "step": "0.01"}),
            "actual_amount": forms.NumberInput(attrs={"min": "0", "step": "0.01"}),
            "status": forms.Select(),
            "due_date": forms.DateInput(attrs={"type": "date"}),
            "vendor": forms.TextInput(attrs={"placeholder": "Optional"}),
            "attachment": forms.ClearableFileInput(),
            "notes": forms.Textarea(attrs={"rows": 3, "placeholder": "Optional"}),
        }
        help_texts = {
            "estimated_amount": "0 allowed.",
            "actual_amount": "0 allowed.",
        }

    def __init__(self, *args, event=None, **kwargs):
        super().__init__(*args, **kwargs)
        if event is not None:
            self.fields["vendor_ref"].queryset = Vendor.objects.filter(event=event).order_by(
                "name"
            )

    def clean(self):
        cleaned = super().clean()
        for field in ("estimated_amount", "actual_amount"):
            value = cleaned.get(field)
            if value is not None and value < 0:
                self.add_error(field, "Valorile negative nu sunt permise.")
        return cleaned


class BudgetCurrencyForm(forms.ModelForm):
    class Meta:
        model = Invitatie
        fields = ("currency",)


class BudgetCategoryForm(forms.ModelForm):
    class Meta:
        model = BudgetCategory
        fields = ("name", "order")
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "Category name"}),
            "order": forms.NumberInput(attrs={"min": "0", "step": "1"}),
        }
        help_texts = {
            "order": "Optional. Lower comes first.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["order"].required = False

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("order") in (None, ""):
            cleaned["order"] = 0
        return cleaned
