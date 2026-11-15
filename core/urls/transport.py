"""Rute: Transport și cazare (ascuns la lansare)."""
from django.urls import path

from core import views
from core.features import rute_cu_flag

urlpatterns = [
    # Transport & Cazare (5.5)
    *rute_cu_flag("transport", [
        path('transport/', views.transport_viewer, name='transport_editor'),
        path('transport/api/', views.transport_save_api, name='transport_save'),
        path('transport/hotel/', views.hotel_create_api, name='hotel_create'),
        path('transport/hotel/<int:hotel_id>/', views.hotel_edit_api, name='hotel_edit'),
        path('inv/<str:slug_or_id>/transport/', views.transport_public, name='transport_public'),
    ]),
]
