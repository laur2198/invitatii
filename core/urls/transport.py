"""Rute: Transport și cazare (ascuns la lansare)."""
from django.urls import path

from core.features import rute_cu_flag
from core.views.transport import (
    hotel_create_api,
    hotel_edit_api,
    transport_public,
    transport_save_api,
    transport_viewer,
)

urlpatterns = [
    # Transport & Cazare (5.5)
    *rute_cu_flag("transport", [
        path('transport/', transport_viewer, name='transport_editor'),
        path('transport/api/', transport_save_api, name='transport_save'),
        path('transport/hotel/', hotel_create_api, name='hotel_create'),
        path('transport/hotel/<int:hotel_id>/', hotel_edit_api, name='hotel_edit'),
        path('inv/<str:slug_or_id>/transport/', transport_public, name='transport_public'),
    ]),
]
