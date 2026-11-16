"""Servicii: verificarea adresei de email (allauth).

Nu blochează accesul la aplicație (ACCOUNT_EMAIL_VERIFICATION = "optional"), dar e obligatorie:
- înainte de plată (checkout Stripe) — din S2;
- înainte de publicarea invitației — din S7, când apare publicarea (paywall-ul B12): view-ul de publicare
  cheamă `poate_publica(user)` (testul e pregătit în test_verificare_email.PublicareS7Test).
"""
from allauth.account.models import EmailAddress


def email_verificat(user) -> bool:
    if not user.is_authenticated or not user.email:
        return False
    return EmailAddress.objects.filter(user=user, email__iexact=user.email, verified=True).exists()


def poate_plati(user) -> bool:
    return email_verificat(user)


def poate_publica(user) -> bool:
    return email_verificat(user)


def trimite_verificare(request, user) -> bool:
    """Creează adresa (dacă lipsește) și trimite linkul de confirmare. Fără efect dacă e deja verificată."""
    if not user.email:
        return False
    adresa = EmailAddress.objects.filter(user=user, email__iexact=user.email).first()
    if adresa is None:
        adresa = EmailAddress.objects.create(user=user, email=user.email.lower(), primary=True, verified=False)
    if adresa.verified:
        return False
    adresa.send_confirmation(request, signup=False)
    return True
