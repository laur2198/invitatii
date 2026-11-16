"""
Authentication views: register and login.
"""
import logging

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.views import PasswordResetView
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme

from core.forms import SignupForm
from core.notificari import notifica_bun_venit
from core.services.limite import MESAJ_LIMITA, inregistrare_limitata, login_limitat, resetare_limitata

logger = logging.getLogger(__name__)


def register_viewer(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    next_url = request.GET.get("next") or request.POST.get("next") or ""

    if request.method == "POST" and inregistrare_limitata(request):  # B19: 5/oră/IP
        messages.error(request, MESAJ_LIMITA)
        return render(request, "register.html", {"form": SignupForm(), "next": next_url}, status=429)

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

    # Rate limit (B25): 10/5 min pe IP + cont, 100/5 min pe IP (CGNAT: mulți useri pe același IP).
    if request.method == "POST" and login_limitat(request, request.POST.get("username")):
        messages.error(request, MESAJ_LIMITA)
        return render(request, "login.html", {"form": AuthenticationForm(), "next": ""}, status=429)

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


class ResetareParolaView(PasswordResetView):
    """Resetarea parolei cu limită (B19): 5/oră pe IP și 3/oră pe adresa de email."""

    template_name = "auth/password_reset.html"
    email_template_name = "auth/password_reset_email.txt"
    subject_template_name = "auth/password_reset_subject.txt"
    success_url = "/parola/resetare/trimis/"

    def post(self, request, *args, **kwargs):
        if resetare_limitata(request, request.POST.get("email")):
            messages.error(request, MESAJ_LIMITA)
            return self.render_to_response(self.get_context_data(form=self.get_form_class()()), status=429)
        return super().post(request, *args, **kwargs)
