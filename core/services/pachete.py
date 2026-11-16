"""Servicii: pachete — ce are voie fiecare invitație (B12). Singurul loc unde se decid drepturile.

Principiul (CLAUDE.md): folosirea e gratuită, rezultatul e plătit. Drepturile țin de INVITAȚIE (pachetul
cumpărat pentru ea), nu de user → se aplică la fel colaboratorilor.

- Gratuit: organizare completă (buget, checklist, desfășurător, invitați/grupuri, plan de mese) + editor.
- Esențial: + publicare (invitație, RSVP).
- Complet: + colaboratori, toate exporturile.
- Premium: + șabloane premium, fără branding, galerie (50 GB).
- Add-on Galerie (pe Esențial / Complet): galerie, 50 GB.

Funcțiile pe pachet stau în cod (testate, versionate); prețurile și limita de invitați stau în DB (`Plan`).
"""
from dataclasses import dataclass

from django.conf import settings as _dj_settings
from django.db.models import Sum

from core.models import Invitatie, Plan, Purchase, Templates

FREE_EVENTS_ALLOWED = getattr(_dj_settings, "FREE_EVENTS_ALLOWED", 1)  # invitații fără pachet, per cont

GRATUIT = "gratuit"
PUBLICARE = "publicare"
COLABORATORI = "colaboratori"
EXPORTURI = "exporturi"
SABLOANE_PREMIUM = "sabloane_premium"
FARA_BRANDING = "fara_branding"
GALERIE = "galerie"

FUNCTII_PE_PACHET = {
    GRATUIT: frozenset(),
    Plan.SLUG_ESENTIAL: frozenset({PUBLICARE}),
    Plan.SLUG_COMPLET: frozenset({PUBLICARE, COLABORATORI, EXPORTURI}),
    Plan.SLUG_PREMIUM: frozenset({PUBLICARE, COLABORATORI, EXPORTURI, SABLOANE_PREMIUM, FARA_BRANDING, GALERIE}),
}
GALERIE_MB = 51200  # 50 GB — Premium și add-on-ul Galerie (decizie 2026-11-16, corectată de la 10 GB)
INVITATI_IMPLICIT = 100  # dacă planul Esențial lipsește din DB

PACHET_MINIM = {  # pentru mesajele „ai nevoie de…”
    PUBLICARE: "Esențial", COLABORATORI: "Complet", EXPORTURI: "Complet",
    SABLOANE_PREMIUM: "Premium", FARA_BRANDING: "Premium", GALERIE: "Premium sau add-on-ul Galerie",
}
DESCRIERE = {
    PUBLICARE: "Publicarea invitației", COLABORATORI: "Colaboratorii", EXPORTURI: "Exporturile",
    SABLOANE_PREMIUM: "Șabloanele premium", FARA_BRANDING: "Invitația fără branding", GALERIE: "Galeria foto/video",
}


@dataclass(frozen=True)
class Drepturi:
    pachet: str               # slug-ul planului sau GRATUIT
    nume_pachet: str
    functii: frozenset
    max_invitati: int         # limită SOFT la RSVP (nu se refuză niciun invitat), strictă la adăugarea manuală
    max_galerie_mb: int       # 0 = fără galerie

    def are(self, functie: str) -> bool:
        return functie in self.functii


def _platite(invitatie):
    return Purchase.objects.filter(invitation=invitatie, status=Purchase.STATUS_PAID).select_related("plan")


def _plan_principal(platite):
    """Cel mai mare pachet plătit (după ordinea din DB); add-on-ul Galerie nu contează aici."""
    planuri = [p.plan for p in platite if p.plan.slug in FUNCTII_PE_PACHET]
    return max(planuri, key=lambda plan: (plan.order, plan.price), default=None)


def _invitati_gratuit() -> int:
    """Gratuitul are aceeași limită ca Esențialul — altfel primul pachet plătit ar avea mai puțin decât gratuitul."""
    esential = Plan.objects.filter(slug=Plan.SLUG_ESENTIAL).only("max_guests").first()
    return esential.max_guests if esential else INVITATI_IMPLICIT


def drepturi(invitatie) -> Drepturi:
    platite = list(_platite(invitatie))
    plan = _plan_principal(platite)
    functii = set(FUNCTII_PE_PACHET[plan.slug if plan else GRATUIT])
    if any(p.plan.slug == Plan.SLUG_GALERIE for p in platite):
        functii.add(GALERIE)
    return Drepturi(
        pachet=plan.slug if plan else GRATUIT,
        nume_pachet=plan.name if plan else "Gratuit",
        functii=frozenset(functii),
        max_invitati=plan.max_guests if plan else _invitati_gratuit(),
        max_galerie_mb=GALERIE_MB if GALERIE in functii else 0,
    )


def are_functie(invitatie, functie: str) -> bool:
    return invitatie is not None and drepturi(invitatie).are(functie)


def mesaj_pachet_necesar(functie: str) -> str:
    return f"{DESCRIERE[functie]}: disponibil(ă) cu pachetul {PACHET_MINIM[functie]}."


# ─── Limite ───────────────────────────────────────────────────────────────────

def persoane_confirmate(invitatie) -> int:
    return invitatie.raspunsuri.filter(confirmare=True).aggregate(n=Sum("numar_persoane"))["n"] or 0


def peste_limita_invitati(invitatie, in_plus: int = 0) -> bool:
    return persoane_confirmate(invitatie) + in_plus > drepturi(invitatie).max_invitati


def spatiu_galerie_ramas(invitatie) -> int:
    """Octeți disponibili în galerie (0 = fără galerie sau plină)."""
    limita = drepturi(invitatie).max_galerie_mb * 1024 * 1024
    folositi = invitatie.gallery_media.aggregate(n=Sum("size"))["n"] or 0
    return max(0, limita - folositi)


def sablon_premium(invitatie) -> bool:
    if not invitatie.sablon:
        return False
    return Templates.objects.filter(template_url=invitatie.sablon, premium=True).exists()


def motive_publicare(invitatie) -> list[str]:
    """Ce lipsește din pachet ca invitația să poată fi publicată (listă goală = nimic)."""
    d = drepturi(invitatie)
    if not d.are(PUBLICARE):
        return ["Publicarea invitației cere un pachet plătit (Esențial, Complet sau Premium)."]
    if sablon_premium(invitatie) and not d.are(SABLOANE_PREMIUM):
        return ["Șablonul ales e premium: publicarea lui cere pachetul Premium (sau alege alt șablon)."]
    return []


# ─── Invitații noi ────────────────────────────────────────────────────────────

def invitatii_fara_pachet(user) -> int:
    platite = Purchase.objects.filter(
        status=Purchase.STATUS_PAID, plan__slug__in=list(FUNCTII_PE_PACHET),
    ).values_list("invitation_id", flat=True)
    return Invitatie.objects.filter(owner=user).exclude(id__in=platite).count()


def poate_crea_invitatie(user) -> tuple[bool, str]:
    """B29: cel mult FREE_EVENTS_ALLOWED invitații active fără pachet per cont. Ștergerea și recrearea nu mai
    aduc nimic gratuit (publicarea cere oricum pachet), deci limita nu se poate ocoli."""
    if invitatii_fara_pachet(user) < FREE_EVENTS_ALLOWED:
        return True, ""
    return False, (
        "Aveți deja o invitație fără pachet. Alegeți un pachet pentru ea (sau ștergeți-o) "
        "ca să creați o invitație nouă."
    )
