"""
Notificări in-app — înlocuiesc email-urile operative trimise către owner/user.

Email-urile care rămân (destinatar extern, fără cont):
  - send_collaborator_invite  → persoana invitată poate să nu aibă cont încă
  - send_ecard_broadcast      → trimis la invitați externi
"""
from __future__ import annotations

import logging

from django.urls import reverse

from core.services.utilizator import prenume_salut

logger = logging.getLogger("core")


def _creeaza(user, tip: str, titlu: str, mesaj: str = "", link: str = "", invitation=None):
    """Creează o notificare în DB. Dacă apare o eroare, logăm și continuăm."""
    try:
        from datetime import timedelta

        from django.utils import timezone

        from core.models import Notificare

        # Deduplicare: skip dacă EXACT aceeași notificare (și titlul) există în ultimele 5 min. B85: fără titlu,
        # al doilea RSVP venit în 5 minute (alt invitat) se pierdea.
        cutoff = timezone.now() - timedelta(minutes=5)
        if Notificare.objects.filter(
            user=user, tip=tip, invitation=invitation, titlu=titlu, created_at__gte=cutoff
        ).exists():
            return

        Notificare.objects.create(
            user=user,
            tip=tip,
            titlu=titlu,
            mesaj=mesaj,
            link=link,
            invitation=invitation,
        )
    except Exception as exc:
        logger.exception("Eroare creare notificare tip=%s user=%s: %s", tip, getattr(user, "id", "?"), exc)


# ---------------------------------------------------------------------------
# Notificări operative (înlocuiesc email-urile)
# ---------------------------------------------------------------------------

def notifica_rsvp_nou(invitation, raspuns) -> None:
    """Notificare owner: a venit un RSVP nou."""
    owner = invitation.owner
    if not owner:
        return
    nume_complet = " ".join(filter(None, [raspuns.prenume, raspuns.nume])) or "Un invitat"
    raspuns_label = {"da": "confirmă prezența", "nu": "refuză", "poate": "poate veni"}.get(
        raspuns.raspuns, raspuns.raspuns
    )
    link = f"{reverse('raspunsurile_mele')}?inv={invitation.id}"
    _creeaza(
        user=owner,
        tip="rsvp_nou",
        titlu=f"{nume_complet} {raspuns_label}",
        mesaj=f"Răspuns primit pentru «{invitation}»."
              + (f" Persoane: {raspuns.numar_persoane}." if raspuns.numar_persoane else ""),
        link=link,
        invitation=invitation,
    )


TITLU_LIMITA_INVITATI = "Invitația a ajuns la plafonul de invitați confirmați"


def notifica_limita_invitati(invitation, max_invitati: int) -> None:
    """Plafonul anti-abuz: un invitat n-a mai putut confirma; organizatorul e anunțat o singură dată per invitație."""
    from core.models import Notificare

    owner = invitation.owner
    if not owner or Notificare.objects.filter(
        invitation=invitation, tip=Notificare.TIP_SISTEM, titlu=TITLU_LIMITA_INVITATI,
    ).exists():
        return
    _creeaza(
        user=owner,
        tip=Notificare.TIP_SISTEM,
        titlu=TITLU_LIMITA_INVITATI,
        mesaj=f"«{invitation}» are deja {max_invitati} de persoane confirmate, plafonul platformei, așa că un invitat "
              "n-a mai putut confirma. Verificați lista (confirmări duble sau false); dacă e corectă, scrieți-ne.",
        link=f"{reverse('raspunsurile_mele')}?inv={invitation.id}",
        invitation=invitation,
    )


def notifica_foto_noua(invitation, uploader_name: str) -> None:
    """Notificare owner: o fotografie/video nouă în galerie."""
    owner = invitation.owner
    if not owner:
        return
    slug = invitation.link_personalizat or str(invitation.id)
    link = reverse("galerie_publica", kwargs={"slug_or_id": slug})
    _creeaza(
        user=owner,
        tip="foto_noua",
        titlu=f"{uploader_name or 'Cineva'} a adăugat media în galerie",
        mesaj=f"Galeria evenimentului «{invitation}» a primit un fișier nou.",
        link=link,
        invitation=invitation,
    )


def notifica_prima_vizualizare(invitation) -> None:
    """Notificare owner: invitația a fost deschisă pentru prima dată."""
    owner = invitation.owner
    if not owner:
        return
    link = f"/invitatie/{invitation.id}/statistici/"
    _creeaza(
        user=owner,
        tip="prima_vizualizare",
        titlu="Invitația ta a fost deschisă pentru prima dată!",
        mesaj=f"«{invitation}» — cineva a vizualizat invitația.",
        link=link,
        invitation=invitation,
    )


def notifica_raport_eveniment(invitation, user) -> None:
    """Notificare user: raportul post-eveniment este disponibil."""
    link = f"/raport/?inv={invitation.id}"
    _creeaza(
        user=user,
        tip="raport",
        titlu=f"Raportul evenimentului «{invitation}» este disponibil",
        mesaj="Poți vedea statisticile finale: confirmați, galerie, buget și melodii.",
        link=link,
        invitation=invitation,
    )


def notifica_plata_confirmata(purchase, user) -> None:
    """Notificare user: plata a fost procesată cu succes."""
    link = reverse("preturi")
    _creeaza(
        user=user,
        tip="plata",
        titlu=f"Plată confirmată — {purchase.plan.name}",
        mesaj=f"Pachetul «{purchase.plan.name}» a fost activat pe contul tău.",
        link=link,
    )


def notifica_bun_venit(user) -> None:
    """Notificare la înregistrare."""
    link = reverse("creare_invitatie")
    _creeaza(
        user=user,
        tip="bun_venit",
        titlu=f"Bun venit, {prenume_salut(user)}!" if prenume_salut(user) else "Bun venit!",
        mesaj="Contul tău Fiori Uniti a fost creat. Începe prin a crea prima ta invitație.",
        link=link,
    )


def notifica_colaborator_acceptat(collab) -> None:
    """Notificare owner: un colaborator a acceptat invitația."""
    owner = collab.invitation.owner
    if not owner:
        return
    link = f"{reverse('colaboratori')}?inv={collab.invitation.id}"
    _creeaza(
        user=owner,
        tip="colaborator",
        titlu=f"{collab.email} a acceptat rolul de {collab.get_role_display()}",
        mesaj=f"Colaborator nou pe evenimentul «{collab.invitation}».",
        link=link,
        invitation=collab.invitation,
    )
