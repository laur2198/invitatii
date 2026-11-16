"""
Gruparea rutelor pe funcționalități, după modulul view-ului.
Ordinea listei e ordinea din MAPA.md. „(ascuns la lansare)” = flag OFF conform CLAUDE.md.
"""

FUNCTIONALITATI = [
    ("public", "Pagini publice și blog", ["core.views.public"]),
    ("autentificare", "Autentificare", ["core.views.autentificare", "django.contrib.auth.views"]),
    ("cont", "Cont", ["core.views.cont"]),
    ("onboarding", "Onboarding", ["core.views.onboarding"]),
    ("dashboard", "Dashboard", ["core.views.dashboard"]),
    ("notificari", "Notificări", ["core.views.notificari"]),
    ("invitatie", "Invitație, catalog și export", ["core.views.invitatie"]),
    ("rsvp", "RSVP, invitați și grupuri", ["core.views.rsvp", "core.views.invitati"]),
    ("galerie", "Galerie", ["core.views.galerie"]),
    ("mese", "Plan de mese", ["core.views.mese"]),
    ("buget", "Buget", ["core.views.buget"]),
    ("checklist", "Checklist", ["core.views.checklist"]),
    ("desfasurator", "Desfășurător", ["core.views.desfasurator"]),
    ("colaboratori", "Colaboratori", ["core.views.colaboratori"]),
    ("statistici", "Statistici invitație", ["core.views.statistici.invitatie"]),
    ("raport", "Raport post-eveniment", ["core.views.raport"]),
    ("plati", "Plăți", ["core.views.plati"]),
    ("suport", "Suport", ["core.views.suport"]),
    ("admin-intern", "Admin intern", ["core.views.admin_intern"]),
    ("monitorizare", "Monitorizare (CSP, healthz)", ["core.views.monitorizare"]),
    ("pwa", "PWA (service worker)", ["core.views.pwa"]),
    ("playlist", "Playlist (ascuns la lansare)", ["core.views.playlist"]),
    ("sondaje", "Sondaje (ascuns la lansare)", ["core.views.sondaje"]),
    ("ecard", "eCard (ascuns la lansare)", ["core.views.ecard"]),
    ("dar-digital", "Dar digital (ascuns la lansare)", ["core.views.dar_digital"]),
    ("wishlist", "Wishlist (ascuns la lansare)", ["core.views.wishlist"]),
    ("transport", "Transport și cazare (ascuns la lansare)", ["core.views.transport"]),
    ("etichete", "Etichete (ascuns la lansare)", ["core.views.etichete"]),
    ("statistici-extinse", "Statistici extinse (ascuns la lansare)", ["core.views.statistici.extinse"]),
    ("seo", "SEO (sitemap, robots)", ["django.contrib.sitemaps.views", "django.views.generic.base"]),
    ("social", "Login social (django-allauth)", ["allauth"]),
]

CHEIE_ALTELE = ("altele", "Altele (negrupate — de adăugat în functionalitati.py)")

# Pachete externe rezumate pe un singur rând (rutele lor nu sunt codul nostru).
CHEI_REZUMATE = {"social"}


# Prefixe de URL care decid funcționalitatea indiferent de modul
# (allauth folosește și RedirectView din Django).
PREFIXE_URL = {"/social/": "social"}


def functionalitate_pentru(modul: str, url: str = ""):
    """(cheie, etichetă) pentru modulul (și URL-ul) unui view."""
    for prefix, cheie_prefix in PREFIXE_URL.items():
        if url.startswith(prefix):
            return next((c, e) for c, e, _ in FUNCTIONALITATI if c == cheie_prefix)
    for cheie, eticheta, module in FUNCTIONALITATI:
        if any(modul == m or modul.startswith(m + ".") for m in module):
            return cheie, eticheta
    return CHEIE_ALTELE


def ordinea(cheie: str) -> int:
    for index, (c, _, _) in enumerate(FUNCTIONALITATI):
        if c == cheie:
            return index
    return len(FUNCTIONALITATI)
