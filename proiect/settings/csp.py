"""Content Security Policy (django-csp 4.0) — B40.

Mod REPORT-ONLY (S2): nu blochează nimic, doar raportează la /csp-report/ (core/views/monitorizare.py),
unde încălcările sunt logate. Trecerea la blocare (CONTENT_SECURITY_POLICY) e în S10, după ce dispar
handler-ele inline (onclick= etc.) din template-uri.

Formatul django-csp ≥ 4.0: un singur dict; setările vechi CSP_* sunt ignorate (de aceea commit-ul 47d295d
„enable CSP nonces” nu avea efect — nu se trimitea niciun antet).
- script-src cu nonce: `<script nonce="{{ request.csp_nonce }}">` în template-uri.
- style-src FĂRĂ nonce: cu un nonce prezent, browserele ignoră 'unsafe-inline', iar template-urile au
  multe atribute style="…" și blocuri <style>.
"""
from csp.constants import NONCE, NONE, SELF

CSP_RAPORT_URL = "/csp-report/"

CONTENT_SECURITY_POLICY_REPORT_ONLY = {
    "EXCLUDE_URL_PREFIXES": ["/admin/"],
    "DIRECTIVES": {
        "default-src": [SELF],
        "script-src": [SELF, NONCE, "https://js.stripe.com", "https://cdn.jsdelivr.net",
                       "https://challenges.cloudflare.com"],
        "style-src": [SELF, "'unsafe-inline'", "https://fonts.googleapis.com"],
        "font-src": [SELF, "https://fonts.gstatic.com"],
        # https: — pozele invitațiilor vin de pe media.fioriuniti.ro, cele private de pe R2 (URL semnat).
        "img-src": [SELF, "data:", "blob:", "https:"],
        "media-src": [SELF, "blob:", "https:"],
        "frame-src": [SELF, "https://js.stripe.com", "https://challenges.cloudflare.com"],
        "connect-src": [SELF, "https://api.stripe.com", "https://challenges.cloudflare.com"],
        "object-src": [NONE],
        "base-uri": [SELF],
        "form-action": [SELF, "https://checkout.stripe.com"],
        "frame-ancestors": [SELF],
        "report-uri": [CSP_RAPORT_URL],
    },
}
