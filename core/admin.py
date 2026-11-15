from django.contrib import admin

from core.models import ArticolBlog, BudgetCategory, BudgetItem, Invitatie, Templates, Vendor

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


@admin.register(ArticolBlog)
class ArticolBlogAdmin(admin.ModelAdmin):
    list_display = ("titlu", "categorie", "publicat", "featured", "created_at")
    list_filter = ("categorie", "publicat", "featured")
    search_fields = ("titlu", "excerpt", "continut_html")
    prepopulated_fields = {"slug": ("titlu",)}
    list_editable = ("publicat", "featured")
    date_hierarchy = "created_at"
    fieldsets = (
        (None, {"fields": ("titlu", "slug", "categorie", "publicat", "featured")}),
        ("Conținut", {"fields": ("excerpt", "continut_html", "imagine")}),
    )
