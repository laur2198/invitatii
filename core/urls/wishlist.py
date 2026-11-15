"""Rute: Wishlist (ascuns la lansare)."""
from django.urls import path

from core import views
from core.features import rute_cu_flag

urlpatterns = [
    # ── Wishlist (7.5) ────────────────────────────────────────────────────────
    *rute_cu_flag("wishlist", [
        path('wishlist/', views.wishlist_dashboard, name='wishlist_dashboard'),
        path('wishlist/api/', views.wishlist_produs_create, name='wishlist_produs_create'),
        path('wishlist/api/<int:produs_id>/', views.wishlist_produs_edit, name='wishlist_produs_edit'),
        path('wishlist/fetch-url/', views.wishlist_fetch_url_api, name='wishlist_fetch_url'),
        path('inv/<str:slug_or_id>/wishlist/', views.wishlist_public_api, name='wishlist_public'),
        path('inv/<str:slug_or_id>/wishlist/<int:produs_id>/rezerva/', views.wishlist_rezerva_api, name='wishlist_rezerva'),
    ]),
]
