"""Rute: Autentificare, resetare parolă, login social."""
from django.contrib.auth.views import (
    LogoutView,
    PasswordResetCompleteView,
    PasswordResetConfirmView,
    PasswordResetDoneView,
)
from django.urls import include, path
from django.views.generic import RedirectView

from core.views.autentificare import ResetareParolaView, login_viewer, register_viewer

urlpatterns = [
    # ── Autentificare ────────────────────────────────────────────────────────
    path('login/', login_viewer, name='login'),
    path('register/', register_viewer, name='register'),
    path('logout/', LogoutView.as_view(next_page='home'), name='logout'),

    # ── Resetare parolă ──────────────────────────────────────────────────────
    path('parola/resetare/', ResetareParolaView.as_view(), name='password_reset'),
    path('parola/resetare/trimis/', PasswordResetDoneView.as_view(
        template_name='auth/password_reset_done.html',
    ), name='password_reset_done'),
    path('parola/resetare/<uidb64>/<token>/', PasswordResetConfirmView.as_view(
        template_name='auth/password_reset_confirm.html',
        success_url='/parola/resetare/gata/',
    ), name='password_reset_confirm'),
    path('parola/resetare/gata/', PasswordResetCompleteView.as_view(
        template_name='auth/password_reset_complete.html',
    ), name='password_reset_complete'),

    # ── Autentificare socială (Google, Facebook) ─────────────────────────────
    # Formularele allauth de login / înregistrare / resetare ar ocoli limitele (și Turnstile) noastre:
    # trimit la view-urile proprii, un singur punct de intrare. Restul rutelor allauth (confirmare email,
    # conturi sociale conectate, schimbare parolă) rămân.
    path('social/login/', RedirectView.as_view(pattern_name='login', query_string=True)),
    path('social/signup/', RedirectView.as_view(pattern_name='register', query_string=True)),
    path('social/password/reset/', RedirectView.as_view(pattern_name='password_reset', query_string=True)),
    path('social/', include('allauth.urls')),
]
