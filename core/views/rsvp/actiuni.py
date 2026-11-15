"""Acțiuni pe un răspuns: ștergere, editare, marcare prezent."""
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponseRedirect, JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from core.models import ActivityLog, GrupInvitati, Raspunsuri
from core.services.acces import user_can_access_event
from core.services.activitate import log_activity
from core.services.rsvp import _parse_positive_int


def _inapoi(request):
    """Redirect la `next` doar dacă e o cale locală (B63: `//site-strain.ro` trecea de `startswith("/")`)."""
    next_url = request.POST.get("next") or ""
    if next_url.startswith("/") and url_has_allowed_host_and_scheme(
            next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return HttpResponseRedirect(next_url)
    return redirect("raspunsurile_mele")


@login_required
@require_POST
def delete_raspuns(request, pk):
    r = get_object_or_404(Raspunsuri, pk=pk)
    if not user_can_access_event(request.user, r.invitatie):
        raise Http404
    name = " ".join(filter(None, [r.prenume, r.nume])) or r.email or "invitat"
    log_activity(r.invitatie, request.user, ActivityLog.ACTION_RSVP_DELETED, f"Șters: {name}")
    r.delete()
    return _inapoi(request)


@login_required
def edit_raspuns(request, pk):
    r = get_object_or_404(Raspunsuri, pk=pk)
    if not user_can_access_event(request.user, r.invitatie):
        raise Http404

    if request.method == "POST":
        raspuns_raw = (request.POST.get("raspuns") or r.raspuns).strip().lower()
        valid = {Raspunsuri.RASPUNS_DA, Raspunsuri.RASPUNS_NU, Raspunsuri.RASPUNS_POATE}
        if raspuns_raw not in valid:
            raspuns_raw = r.raspuns
        r.raspuns = raspuns_raw
        r.confirmare = raspuns_raw == Raspunsuri.RASPUNS_DA
        r.prenume = (request.POST.get("prenume") or r.prenume).strip()
        r.nume = (request.POST.get("nume") or r.nume).strip()
        r.email = (request.POST.get("email") or "").strip()
        r.numar_persoane = _parse_positive_int(
            (request.POST.get("numar_persoane") or "").strip(), default=r.numar_persoane
        )
        meniu = (request.POST.get("meniu") or "").strip()
        if meniu in dict(Raspunsuri.MENIU_CHOICES):
            r.meniu = meniu
        r.alergii = (request.POST.get("alergii") or "").strip()
        r.mesaj = (request.POST.get("mesaj") or "").strip()
        r.save()
        # Update group memberships
        grup_ids = request.POST.getlist("grupuri[]")
        valid_grupuri = GrupInvitati.objects.filter(pk__in=grup_ids, invitatie=r.invitatie)
        r.grupuri.set(valid_grupuri)
        return _inapoi(request)

    # GET: return JSON for modal population
    grupuri_inv = list(GrupInvitati.objects.filter(invitatie=r.invitatie).values("id", "nume", "culoare"))
    grupuri_sel = list(r.grupuri.values_list("id", flat=True))
    return JsonResponse({
        "id": str(r.pk),
        "prenume": r.prenume,
        "nume": r.nume,
        "email": r.email,
        "raspuns": r.raspuns,
        "numar_persoane": r.numar_persoane,
        "meniu": r.meniu,
        "alergii": r.alergii,
        "mesaj": r.mesaj,
        "grupuri_disponibile": grupuri_inv,
        "grupuri_selectate": grupuri_sel,
    })


@login_required
@require_POST
def toggle_present(request, pk):
    r = get_object_or_404(Raspunsuri, pk=pk)
    if not user_can_access_event(request.user, r.invitatie):
        raise Http404
    r.is_present = not r.is_present
    r.save(update_fields=["is_present"])
    if r.is_present:
        name = " ".join(filter(None, [r.prenume, r.nume])) or "invitat"
        log_activity(r.invitatie, request.user, ActivityLog.ACTION_RSVP_PRESENT, f"Prezent: {name}")
    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return JsonResponse({"is_present": r.is_present})
    return _inapoi(request)
