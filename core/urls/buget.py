"""Rute: Bugetul."""
from django.urls import path

from core import views

urlpatterns = [
    # ── Budget ────────────────────────────────────────────────────────────────
    path('buget/', views.budget_summary, name='budget_summary'),
    path('buget/export/', views.budget_export_summary, name='budget_export_summary'),
    path('buget/export/pdf/', views.budget_export_pdf, name='budget_export_pdf'),
    path('buget/categorie/noua/', views.budget_category_create, name='budget_category_create'),
    path('buget/categorie/<int:category_id>/', views.budget_category_detail, name='budget_category_detail'),
    path('buget/categorie/<int:category_id>/editare/', views.budget_category_edit, name='budget_category_edit'),
    path('buget/categorie/<int:category_id>/sterge/', views.budget_category_delete, name='budget_category_delete'),
    path('buget/categorie/<int:category_id>/sus/', views.budget_category_move_up, name='budget_category_move_up'),
    path('buget/categorie/<int:category_id>/jos/', views.budget_category_move_down, name='budget_category_move_down'),
    path('buget/categorie/<int:category_id>/export/', views.budget_export_category, name='budget_export_category'),
    path('buget/item/nou/<int:category_id>/', views.budget_item_create, name='budget_item_create'),
    path('buget/item/<int:item_id>/editare/', views.budget_item_edit, name='budget_item_edit'),
    path('buget/item/<int:item_id>/sterge/', views.budget_item_delete, name='budget_item_delete'),
]
