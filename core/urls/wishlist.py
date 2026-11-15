"""Rute: Wishlist (ascuns la lansare)."""
from django.urls import path

from core.features import rute_cu_flag
from core.views.wishlist import (
    wishlist_dashboard,
    wishlist_fetch_url_api,
    wishlist_produs_create,
    wishlist_produs_edit,
    wishlist_public_api,
    wishlist_rezerva_api,
)

urlpatterns = [
    # ── Wishlist (7.5) ────────────────────────────────────────────────────────
    *rute_cu_flag("wishlist", [
        path('wishlist/', wishlist_dashboard, name='wishlist_dashboard'),
        path('wishlist/api/', wishlist_produs_create, name='wishlist_produs_create'),
        path('wishlist/api/<int:produs_id>/', wishlist_produs_edit, name='wishlist_produs_edit'),
        path('wishlist/fetch-url/', wishlist_fetch_url_api, name='wishlist_fetch_url'),
        path('inv/<str:slug_or_id>/wishlist/', wishlist_public_api, name='wishlist_public'),
        path('inv/<str:slug_or_id>/wishlist/<int:produs_id>/rezerva/', wishlist_rezerva_api, name='wishlist_rezerva'),
    ]),
]
