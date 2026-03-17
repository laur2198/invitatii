from django.urls import path
from . import views

app_name = 'finance'

urlpatterns = [
    path('', views.budget_summary, name='summary'),
    # path('item/new/<int:cat_id>/', views.item_create, name='item_create'),
    # ... adaugă restul rutelor aici
]