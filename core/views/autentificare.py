"""
Authentication views: register and login.
"""
import logging

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.forms import AuthenticationForm
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme

from core.forms import SignupForm
from core.notificari import notifica_bun_venit

logger = logging.getLogger(__name__)


def register_viewer(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    next_url = request.GET.get("next") or request.POST.get("next") or ""

    if request.method == "POST":
        form = SignupForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Cu 2 backend-uri configurate, login() fără authenticate() cere backend explicit.
            login(request, user, backend="django.contrib.auth.backends.ModelBackend")
            try:
                notifica_bun_venit(user)
            except Exception:  # notificarea nu trebuie să blocheze înregistrarea
                logger.exception("Notificarea de bun venit a eșuat (user %s)", user.pk)
            if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                return redirect(next_url)
            return redirect("dashboard")
    else:
        form = SignupForm()

    return render(request, "register.html", {"form": form, "next": next_url})


def login_viewer(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    # Rate limit: max 10 încercări per IP în 5 minute
    if request.method == "POST":
        from django_ratelimit.core import is_ratelimited
        limited = is_ratelimited(
            request,
            group="login",
            key="ip",
            rate="10/5m",
            method="POST",
            increment=True,
        )
        if limited:
            messages.error(request, "Prea multe încercări. Încearcă din nou în câteva minute.")
            return render(request, "login.html", {"form": AuthenticationForm(), "next": ""})

    next_url = request.GET.get("next") or request.POST.get("next") or ""

    if request.method == "POST":
        form = AuthenticationForm(data=request.POST)
        if form.is_valid():
            user = form.get_user()

            # "Ține-mă minte" — extinde sesiunea la 30 de zile
            if request.POST.get("remember"):
                request.session.set_expiry(60 * 60 * 24 * 30)
            else:
                request.session.set_expiry(0)  # expiră la închiderea browserului

            login(request, user)

            # Redirecționează la pagina cerută dacă e safe
            if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                return redirect(next_url)
            return redirect("dashboard")
    else:
        form = AuthenticationForm()

    return render(request, "login.html", {"form": form, "next": next_url})
