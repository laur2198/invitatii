"""Adaptoare allauth.

- Linkul de confirmare a emailului = SITE_URL + rută (ca restul emailurilor; B69), nu host-ul cererii.
- Emailurile allauth (confirmare email etc.) se compun în cerere și pleacă prin Celery, cu reîncercare.
- B18: conturile create prin Google/Facebook primesc username aleator, ca cele din formular.
"""
from allauth.account.adapter import DefaultAccountAdapter
from allauth.account.utils import user_username
from django.contrib.sites.shortcuts import get_current_site

from core.emails import url_site


class AdaptorCont(DefaultAccountAdapter):
    def populate_username(self, request, user):
        from core.services.cont_nou import username_aleator
        if not user_username(user):
            user_username(user, username_aleator())

    def get_email_confirmation_url(self, request, emailconfirmation):
        return url_site("account_confirm_email", key=emailconfirmation.key)

    def send_mail(self, template_prefix: str, email: str, context: dict) -> None:
        from core.tasks import email_brut, programeaza
        ctx = {"email": email, "current_site": get_current_site(None), **context}
        mesaj = self.render_mail(template_prefix, email, ctx)
        alternative = [[continut, tip] for continut, tip in getattr(mesaj, "alternatives", [])]
        programeaza(email_brut, {"subiect": mesaj.subject, "corp": mesaj.body, "tip": mesaj.content_subtype,
                                 "de_la": mesaj.from_email, "catre": list(mesaj.to), "alternative": alternative})
