"""Rute: Bugetul."""
from django.urls import path

from core.views.buget.articole import budget_item_create, budget_item_delete, budget_item_edit
from core.views.buget.categorii import (
    budget_category_create,
    budget_category_delete,
    budget_category_detail,
    budget_category_edit,
    budget_category_move_down,
    budget_category_move_up,
)
from core.views.buget.export import budget_export_category, budget_export_pdf, budget_export_summary
from core.views.buget.sumar import budget_summary

urlpatterns = [
    # ── Budget ────────────────────────────────────────────────────────────────
    path('buget/', budget_summary, name='budget_summary'),
    path('buget/export/', budget_export_summary, name='budget_export_summary'),
    path('buget/export/pdf/', budget_export_pdf, name='budget_export_pdf'),
    path('buget/categorie/noua/', budget_category_create, name='budget_category_create'),
    path('buget/categorie/<int:category_id>/', budget_category_detail, name='budget_category_detail'),
    path('buget/categorie/<int:category_id>/editare/', budget_category_edit, name='budget_category_edit'),
    path('buget/categorie/<int:category_id>/sterge/', budget_category_delete, name='budget_category_delete'),
    path('buget/categorie/<int:category_id>/sus/', budget_category_move_up, name='budget_category_move_up'),
    path('buget/categorie/<int:category_id>/jos/', budget_category_move_down, name='budget_category_move_down'),
    path('buget/categorie/<int:category_id>/export/', budget_export_category, name='budget_export_category'),
    path('buget/item/nou/<int:category_id>/', budget_item_create, name='budget_item_create'),
    path('buget/item/<int:item_id>/editare/', budget_item_edit, name='budget_item_edit'),
    path('buget/item/<int:item_id>/sterge/', budget_item_delete, name='budget_item_delete'),
]
