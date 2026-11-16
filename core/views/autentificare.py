"""
Authentication views: register and login.
"""
import logging
from urllib.parse import urlparse

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import PasswordResetView
from django.http import HttpResponseRedirect
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme

from core.forms import LoginEmailForm, SignupForm
from core.services.cont_nou import la_cont_nou
from core.services.limite import MESAJ_LIMITA, inregistrare_limitata, login_limitat, resetare_limitata
from core.services.turnstile import MESAJ as MESAJ_TURNSTILE
from core.services.turnstile import turnstile_valid
from core.services.verificare_email import trimite_verificare

logger = logging.getLogger(__name__)


def _refuz_inregistrare(request, next_url):
    """Înainte de formular: limita de înregistrări (B19) și Turnstile. Răspunsul de refuz sau None."""
    if inregistrare_limitata(request):  # 5/oră/IP
        messages.error(request, MESAJ_LIMITA)
        return render(request, "register.html", {"form": SignupForm(), "next": next_url}, status=429)
    if not turnstile_valid(request):
        messages.error(request, MESAJ_TURNSTILE)
        return render(request, "register.html", {"form": SignupForm(request.POST), "next": next_url}, status=400)
    return None


def _dupa_inregistrare(request, user, next_url):
    # Cu 2 backend-uri configurate, login() fără authenticate() cere backend explicit.
    login(request, user, backend="django.contrib.auth.backends.ModelBackend")
    la_cont_nou(user)
    if trimite_verificare(request, user):
        messages.info(request, "Ți-am trimis un email de confirmare. Confirmarea e necesară înainte de plată.")
    # Un `next` sigur are prioritate (ex. linkul prin care un naș acceptă colaborarea); paginile de
    # organizare trimit oricum la onboarding (OnboardingMiddleware) dacă nu există nicio invitație.
    if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        return redirect(next_url)
    return redirect("onboarding")


def register_viewer(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    next_url = request.GET.get("next") or request.POST.get("next") or ""
    if request.method != "POST":
        return render(request, "register.html", {"form": SignupForm(), "next": next_url})
    refuz = _refuz_inregistrare(request, next_url)
    if refuz:
        return refuz
    form = SignupForm(request.POST)
    if form.is_valid():
        return _dupa_inregistrare(request, form.save(), next_url)
    return render(request, "register.html", {"form": form, "next": next_url})


def login_viewer(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    # Rate limit (B25): 10/5 min pe IP + cont (email), 100/5 min pe IP (CGNAT: mulți useri pe același IP).
    if request.method == "POST" and login_limitat(request, request.POST.get("email")):
        messages.error(request, MESAJ_LIMITA)
        return render(request, "login.html", {"form": LoginEmailForm(request), "next": ""}, status=429)

    next_url = request.GET.get("next") or request.POST.get("next") or ""

    if request.method == "POST":
        form = LoginEmailForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()

            # "Ține-mă minte" — extinde sesiunea la 30 de zile
            if request.POST.get("remember"):
                request.session.set_expiry(60 * 60 * 24 * 30)
            else:
                request.session.set_expiry(0)  # expiră la închiderea browserului

            login(request, user)  # backend-ul e cel care l-a autentificat (allauth, după email)

            # Redirecționează la pagina cerută dacă e safe
            if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                return redirect(next_url)
            return redirect("dashboard")
    else:
        form = LoginEmailForm(request)

    return render(request, "login.html", {"form": form, "next": next_url})


class ResetareParolaView(PasswordResetView):
    """Resetarea parolei cu limită (B19): 5/oră pe IP și 3/oră pe adresa de email."""

    template_name = "auth/password_reset.html"
    email_template_name = "auth/password_reset_email.txt"
    subject_template_name = "auth/password_reset_subject.txt"
    success_url = "/parola/resetare/trimis/"

    def form_valid(self, form):
        """B69: domeniul și protocolul linkului vin din SITE_URL, nu din `Site` (implicit „example.com”)."""
        site = urlparse(settings.SITE_URL)
        form.save(domain_override=site.netloc, use_https=site.scheme == "https", request=self.request,
                  token_generator=self.token_generator, from_email=self.from_email,
                  email_template_name=self.email_template_name, subject_template_name=self.subject_template_name,
                  html_email_template_name=self.html_email_template_name, extra_email_context=self.extra_email_context)
        return HttpResponseRedirect(self.get_success_url())

    def post(self, request, *args, **kwargs):
        if resetare_limitata(request, request.POST.get("email")):
            messages.error(request, MESAJ_LIMITA)
            return self.render_to_response(self.get_context_data(form=self.get_form_class()()), status=429)
        if not turnstile_valid(request):
            messages.error(request, MESAJ_TURNSTILE)
            return self.render_to_response(self.get_context_data(form=self.get_form_class()(request.POST)),
                                           status=400)
        return super().post(request, *args, **kwargs)
