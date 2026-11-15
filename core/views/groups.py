"""
Grupuri & Etichete views.
"""
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from core.models import GrupInvitati, Invitatie, Raspunsuri

from core.services.acces import _get_accessible_events, user_can_access_event


@login_required
def grupuri_dashboard(request):
    invitatii = _get_accessible_events(request.user).order_by("-created_at")

    if request.method == "POST":
        action = (request.POST.get("action") or "").strip()

        if action == "create":
            inv_id = request.POST.get("invitatie_id")
            inv = get_object_or_404(Invitatie, id=inv_id)
            if not user_can_access_event(request.user, inv):
                raise Http404
            nume = (request.POST.get("nume") or "").strip()
            culoare = (request.POST.get("culoare") or "#172a1e").strip()
            if nume:
                GrupInvitati.objects.get_or_create(
                    invitatie=inv, nume=nume, defaults={"culoare": culoare}
                )

        elif action == "delete":
            grup_pk = request.POST.get("grup_pk")
            grup = get_object_or_404(GrupInvitati, pk=grup_pk)
            if not user_can_access_event(request.user, grup.invitatie):
                raise Http404
            grup.delete()

        elif action == "rename":
            grup_pk = request.POST.get("grup_pk")
            grup = get_object_or_404(GrupInvitati, pk=grup_pk)
            if not user_can_access_event(request.user, grup.invitatie):
                raise Http404
            nou_nume = (request.POST.get("nume") or "").strip()
            culoare = (request.POST.get("culoare") or "").strip()
            if nou_nume:
                grup.nume = nou_nume
            if culoare:
                grup.culoare = culoare
            grup.save()

        return redirect("grupuri_dashboard")

    accessible_ids = invitatii.values_list("id", flat=True)
    grupuri = (
        GrupInvitati.objects.filter(invitatie_id__in=accessible_ids)
        .select_related("invitatie")
        .annotate(
            total_membri=Count("membri"),
            confirmati=Count("membri", filter=Q(membri__raspuns=Raspunsuri.RASPUNS_DA)),
            nu_vin=Count("membri", filter=Q(membri__raspuns=Raspunsuri.RASPUNS_NU)),
            poate=Count("membri", filter=Q(membri__raspuns=Raspunsuri.RASPUNS_POATE)),
        )
    )

    context = {
        "invitatii": invitatii,
        "grupuri": grupuri,
        "sidebar_active": "grupuri",
    }
    return render(request, "utilizator/grupuri.html", context)


@login_required
def grup_detail(request, pk):
    grup = get_object_or_404(
        GrupInvitati.objects.select_related("invitatie"), pk=pk
    )
    if not user_can_access_event(request.user, grup.invitatie):
        raise Http404

    membri = grup.membri.all().order_by("nume", "prenume")
    context = {
        "grup": grup,
        "membri": membri,
        "sidebar_active": "grupuri",
    }
    return render(request, "utilizator/grup_detail.html", context)


@login_required
@require_POST
def raspuns_toggle_grup(request, raspuns_pk, grup_pk):
    r = get_object_or_404(Raspunsuri, pk=raspuns_pk)
    grup = get_object_or_404(GrupInvitati, pk=grup_pk)

    if not user_can_access_event(request.user, r.invitatie):
        raise Http404
    if r.invitatie_id != grup.invitatie_id:
        return JsonResponse({"error": "Grupul nu aparține acestei invitații."}, status=400)

    if r.grupuri.filter(pk=grup_pk).exists():
        r.grupuri.remove(grup)
        added = False
    else:
        r.grupuri.add(grup)
        added = True

    return JsonResponse({"added": added, "grup_id": grup_pk, "grup_name": grup.nume, "grup_culoare": grup.culoare})
