from django.contrib import admin
from core.models import BudgetCategory, BudgetItem, Invitatie, Templates, Vendor
# Register your models here.

admin.site.register(Invitatie)
admin.site.register(Templates)


@admin.register(BudgetCategory)
class BudgetCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "event", "order", "created_at")
    search_fields = ("name", "event__nume_mireasa", "event__prenume_mire")
    list_filter = ("event",)


@admin.register(BudgetItem)
class BudgetItemAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "estimated_amount", "actual_amount", "status")
    search_fields = ("title", "vendor", "category__name")
    list_filter = ("status", "category")


@admin.register(Vendor)
class VendorAdmin(admin.ModelAdmin):
    list_display = ("name", "event", "email", "phone")
    search_fields = ("name", "email", "phone", "event__nume_mireasa", "event__prenume_mire")
    list_filter = ("event",)
