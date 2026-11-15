"""Rute: Autentificare, resetare parolă, login social."""
from django.contrib.auth.views import (
    LogoutView,
    PasswordResetCompleteView,
    PasswordResetConfirmView,
    PasswordResetDoneView,
    PasswordResetView,
)
from django.urls import include, path

from core.views.autentificare import login_viewer, register_viewer

urlpatterns = [
    # ── Autentificare ────────────────────────────────────────────────────────
    path('login/', login_viewer, name='login'),
    path('register/', register_viewer, name='register'),
    path('logout/', LogoutView.as_view(next_page='home'), name='logout'),

    # ── Resetare parolă ──────────────────────────────────────────────────────
    path('parola/resetare/', PasswordResetView.as_view(
        template_name='auth/password_reset.html',
        email_template_name='auth/password_reset_email.txt',
        subject_template_name='auth/password_reset_subject.txt',
        success_url='/parola/resetare/trimis/',
    ), name='password_reset'),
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
    path('social/', include('allauth.urls')),
]
