"""Servicii: păstrarea galeriei 12 luni de la nuntă (S8) — singura ștergere automată de date ale clienților.

Calendarul, pe invitație — doar cu data EXACTĂ a nunții (`data_nunti`) și cu fișiere în galerie:
1. Remindere către organizator, fiecare cu link direct spre arhiva ZIP: la 11 luni după nuntă, cu 14 zile și cu
   2 zile înainte de „termen” (12 luni). Fiecare pleacă o singură dată (PastrareGalerie). Dacă jobul a lipsit și
   sunt restante mai multe, pleacă doar cel mai recent (fără rafală), iar cele anterioare se consideră acoperite.
2. Termenul (12 luni): media e MARCATĂ — nu mai apare în galerie, upload-ul se închide. Doar dacă ultimul reminder
   a plecat de cel puțin 2 zile: un reminder întârziat amână marcarea, nu o scurtează.
3. Încă 7 zile de grație (de la marcare), apoi ștergerea efectivă din R2 și din DB. În grație, `restaureaza`
   anulează marcarea (cerere la suport, de obicei cu data nunții corectată).
Invitațiile șterse de organizator (soft delete) trec prin aceiași pași, fără emailuri.

Siguranță: fiecare rulare loghează ce marchează / șterge (invitația, numărul de fișiere, MB — fără date personale)
și are o limită pe etapă (LIMITA_PE_RULARE). Peste limită nu se atinge NIMIC din etapa respectivă, iar Sentry
primește o alertă: un val neașteptat e mai probabil un bug (ex. date greșite) decât realitate. După verificare:
`python manage.py pastrare_galerie --limita N`.
"""
import calendar
import logging
from datetime import date, timedelta

import sentry_sdk
from django.db import transaction
from django.db.models import Exists, OuterRef, Sum
from django.utils import timezone

from core.models import GalleryMedia, Invitatie, PastrareGalerie

logger = logging.getLogger(__name__)

LUNI_PASTRARE = 12
GRATIE = timedelta(days=7)
DUPA_ULTIMUL_REMINDER = timedelta(days=2)
LIMITA_PE_RULARE = 20
# (câmpul din PastrareGalerie, tipul emailului, cât înainte de termen — sau None = la 11 luni de la nuntă)
REMINDERE = (("reminder_11_luni_la", "11_luni", None),
             ("reminder_14_zile_la", "14_zile", timedelta(days=14)),
             ("reminder_2_zile_la", "2_zile", timedelta(days=2)))
# Se marchează doar fișierele „gata”: un rând în încărcare / procesare restaurat ar deveni „gata” nevalidat (B56).
# Ștergerea finală le ia pe toate; upload-ul e închis de la marcare.
NEATINSE = (GalleryMedia.STARE_GATA,)


def plus_luni(zi: date, luni: int) -> date:
    """`zi` + `luni` (și negativ); 29 februarie → ultima zi a lunii."""
    index = zi.year * 12 + zi.month - 1 + luni
    an, luna = divmod(index, 12)
    return date(an, luna + 1, min(zi.day, calendar.monthrange(an, luna + 1)[1]))


def termen(invitatie) -> date:
    return plus_luni(invitatie.data_nunti, LUNI_PASTRARE)


def data_disparitiei(invitatie, azi: date | None = None) -> date:
    """Ziua în care media dispare din galerie, așa cum o anunță emailul (niciodată mai devreme de azi + 2 zile)."""
    azi = azi or timezone.localdate()
    return max(termen(invitatie), azi + DUPA_ULTIMUL_REMINDER)


def galerie_expirata(invitatie) -> bool:
    """Marcată (sau deja ștearsă): galeria nu mai primește fișiere."""
    return PastrareGalerie.objects.filter(invitatie=invitatie, marcata_la__isnull=False).exists()


def _media(invitatie):
    return GalleryMedia.toate.filter(invitation=invitatie)


def _rezumat(invitatie, stari=None) -> tuple[int, float]:
    qs = _media(invitatie) if stari is None else _media(invitatie).filter(stare__in=stari)
    agregat = qs.aggregate(n=Sum("size"))
    return qs.count(), round((agregat["n"] or 0) / (1024 * 1024), 1)


def _candidate(azi: date):
    """Invitațiile cu data exactă, nunta acum ≥ 11 luni, cu fișiere în galerie, încă neșterse."""
    cu_fisiere = GalleryMedia.toate.filter(invitation=OuterRef("pk")).exclude(stare=GalleryMedia.STARE_RESPINS)
    return (Invitatie.all_objects.filter(data_nunti__isnull=False, data_nunti__lte=plus_luni(azi, -11))
            .filter(Exists(cu_fisiere)).exclude(pastrare_galerie__stearsa_la__isnull=False)
            .select_related("owner", "pastrare_galerie").order_by("data_nunti", "pk"))


def _alerta(etapa: str, numar: int, limita: int) -> None:
    mesaj = (f"Păstrare galerie: {numar} invitații de {etapa} > limita de {limita} pe rulare. Nu s-a atins nimic; "
             f"verifică lista din log, apoi rulează manual `pastrare_galerie --limita N`.")
    logger.error(mesaj)
    sentry_sdk.capture_message(mesaj, level="error")


# ── 1. Remindere ───────────────────────────────────────────────────────────

def _reminder_restant(invitatie, pastrare, azi):
    """Indexul celui mai recent reminder ajuns la termen și netrimis, sau None."""
    if pastrare and pastrare.marcata_la:
        return None
    restant = None
    for i, (camp, _tip, inainte) in enumerate(REMINDERE):
        cand = plus_luni(invitatie.data_nunti, 11) if inainte is None else termen(invitatie) - inainte
        if azi >= cand and not (pastrare and getattr(pastrare, camp)):
            restant = i
    return restant


def _trimite_reminder(invitatie, index, acum) -> None:
    from core.tasks import email_pastrare_galerie, programeaza
    with transaction.atomic():
        pastrare, _ = PastrareGalerie.objects.select_for_update().get_or_create(invitatie=invitatie)
        if _reminder_restant(invitatie, pastrare, timezone.localdate(acum)) != index:
            return  # între timp, altă rulare l-a trimis
        for camp, _tip, _inainte in REMINDERE[:index + 1]:
            if not getattr(pastrare, camp):
                setattr(pastrare, camp, acum)  # anterioarele restante: acoperite de acesta
        pastrare.save()
        if invitatie.owner_id and invitatie.deleted_at is None:
            programeaza(email_pastrare_galerie, invitatie.pk, REMINDERE[index][1])


# ── 2. Marcare și 3. ștergere ─────────────────────────────────────────────

def _de_marcat(candidate, azi, acum):
    gata = []
    for inv in candidate:
        p = getattr(inv, "pastrare_galerie", None)
        if (p and not p.marcata_la and azi >= termen(inv) and p.reminder_2_zile_la
                and acum >= p.reminder_2_zile_la + DUPA_ULTIMUL_REMINDER):
            gata.append(inv)
    return gata


def _de_sters(candidate, azi, acum):
    return [inv for inv in candidate
            if (p := getattr(inv, "pastrare_galerie", None)) and p.marcata_la and not p.stearsa_la
            and acum >= p.marcata_la + GRATIE and azi >= termen(inv)]


def _marcheaza(invitatie, acum) -> None:
    numar, mb = _rezumat(invitatie, NEATINSE)
    with transaction.atomic():
        _media(invitatie).filter(stare__in=NEATINSE).update(stare=GalleryMedia.STARE_MARCAT)
        PastrareGalerie.objects.filter(invitatie=invitatie).update(marcata_la=acum)
    logger.info("Păstrare galerie: invitația %s marcată (%s fișiere, %s MB); ștergere după %s",
                invitatie.pk, numar, mb, timezone.localdate(acum + GRATIE))


def _sterge(invitatie, acum) -> None:
    numar, mb = _rezumat(invitatie)
    octeti = _media(invitatie).aggregate(n=Sum("size"))["n"] or 0
    for media in _media(invitatie):
        for fisier in (media.file, media.fisier_web):
            if fisier:
                fisier.storage.delete(fisier.name)  # o eroare oprește invitația: rândurile rămân, mâine se reia
        media.delete()
    PastrareGalerie.objects.filter(invitatie=invitatie).update(
        stearsa_la=acum, fisiere_sterse=numar, octeti_stersi=octeti)
    logger.info("Păstrare galerie: invitația %s ștearsă (%s fișiere, %s MB)", invitatie.pk, numar, mb)


def _etapa(nume, invitatii, actiune, acum, limita, dry_run, scrie) -> int:
    for inv in invitatii:  # ce urmează să se întâmple, în log înainte de orice (fără date personale)
        numar, mb = _rezumat(inv)
        linie = f"Păstrare galerie, {nume}: invitația {inv.pk} — {numar} fișiere, {mb} MB"
        logger.info(linie)
        scrie(linie)
    if len(invitatii) > limita:
        _alerta(nume, len(invitatii), limita)
        return 0
    if dry_run:
        return len(invitatii)
    reusite = 0
    for inv in invitatii:
        try:
            actiune(inv, acum)
            reusite += 1
        except Exception:  # o invitație cu probleme (ex. R2 indisponibil) nu oprește restul; mâine se reia
            logger.exception("Păstrare galerie: %s eșuat (invitația %s)", nume, inv.pk)
    return reusite


def ruleaza(acum=None, limita: int = LIMITA_PE_RULARE, dry_run: bool = False, scrie=None) -> dict:
    """O rulare zilnică (Celery beat) sau manuală. Întoarce câte remindere / marcări / ștergeri s-au făcut."""
    scrie = scrie or (lambda _m: None)
    acum = acum or timezone.now()
    azi = timezone.localdate(acum)
    candidate = list(_candidate(azi))
    rezultat = {"remindere": 0, "marcate": 0, "sterse": 0}
    for inv in candidate:
        index = _reminder_restant(inv, getattr(inv, "pastrare_galerie", None), azi)
        if index is not None:
            scrie(f"  reminder {REMINDERE[index][1]}: invitația {inv.pk}")
            if not dry_run:
                _trimite_reminder(inv, index, acum)
            rezultat["remindere"] += 1
    candidate = list(_candidate(azi))  # cu PastrareGalerie proaspăt creat
    rezultat["marcate"] = _etapa("marcare", _de_marcat(candidate, azi, acum), _marcheaza, acum, limita, dry_run,
                                 scrie)
    rezultat["sterse"] = _etapa("ștergere", _de_sters(candidate, azi, acum), _sterge, acum, limita, dry_run, scrie)
    logger.info("Păstrare galerie: %s", rezultat)
    return rezultat


def restaureaza(invitatie) -> bool:
    """În perioada de grație: media marcată redevine vizibilă, iar reminderele pornesc din nou de la zero
    (altfel jobul ar marca-o iar a doua zi). Are sens cu data nunții corectată. False dacă nu e marcată."""
    with transaction.atomic():
        pastrare = PastrareGalerie.objects.select_for_update().filter(
            invitatie=invitatie, marcata_la__isnull=False, stearsa_la__isnull=True).first()
        if pastrare is None:
            return False
        _media(invitatie).filter(stare=GalleryMedia.STARE_MARCAT).update(stare=GalleryMedia.STARE_GATA)
        pastrare.delete()
    logger.info("Păstrare galerie: invitația %s restaurată", invitatie.pk)
    return True
