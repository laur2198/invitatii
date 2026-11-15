"""
Views pentru notificările in-app.
"""
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST

from core.models import Notificare


@login_required
def notificari_api(request):
    """
    GET /notificari/api/
    Returnează JSON cu: numărul necitite + ultimele 10 notificări.
    Folosit de bell icon din header pentru polling/refresh.
    """
    qs = Notificare.objects.filter(user=request.user).order_by("-created_at")
    unread_count = qs.filter(citita=False).count()
    recent = qs[:10]

    items = [
        {
            "id": n.id,
            "tip": n.tip,
            "titlu": n.titlu,
            "mesaj": n.mesaj,
            "link": n.link,
            "citita": n.citita,
            "created_at": n.created_at.isoformat(),
        }
        for n in recent
    ]
    return JsonResponse({"unread": unread_count, "notificari": items})


@login_required
def notificari_viewer(request):
    """
    GET /notificari/
    Pagina completa cu toate notificarile.
    """
    qs = Notificare.objects.filter(user=request.user).order_by("-created_at")

    from django.core.paginator import Paginator
    paginator = Paginator(qs, 20)
    page_obj = paginator.get_page(request.GET.get("page", 1))

    # Marcheaza ca citite toate cele vizualizate pe pagina curenta
    ids_pagina = [n.id for n in page_obj]
    if ids_pagina:
        Notificare.objects.filter(id__in=ids_pagina, citita=False).update(citita=True)

    return render(request, "utilizator/notificari.html", {
        "page_obj": page_obj,
        "is_paginated": paginator.num_pages > 1,
        "sidebar_active": "notificari",
    })


@login_required
@require_POST
def notificare_citita(request, pk: int):
    """POST /notificari/<pk>/citit/ — marcheaza o notificare ca citita."""
    actualizate = Notificare.objects.filter(pk=pk, user=request.user).update(citita=True)
    if not actualizate:  # inexistentă sau a altui user (B52)
        return JsonResponse({"ok": False}, status=404)
    return JsonResponse({"ok": True})


@login_required
@require_POST
def notificari_toate_citite(request):
    """POST /notificari/toate-citite/ — marcheaza toate ca citite."""
    Notificare.objects.filter(user=request.user, citita=False).update(citita=True)
    return JsonResponse({"ok": True})
