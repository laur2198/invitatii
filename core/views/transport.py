import json

from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_http_methods

from core.models import HotelRecomandat, Invitatie, TransportInfo
from core.services.acces import _get_accessible_events, _get_selected_event


def _get_inv_from_body(request):
    try:
        data = json.loads(request.body)
        inv_id = data.get("inv")
        if not inv_id:
            return None, None, JsonResponse({"error": "inv required"}, status=400)
        inv = _get_accessible_events(request.user).filter(id=inv_id).first()
        if not inv:
            return None, None, JsonResponse({"error": "not found"}, status=404)
        return inv, data, None
    except (ValueError, ValidationError):  # JSON invalid sau inv care nu e UUID
        return None, None, JsonResponse({"error": "bad request"}, status=400)


@login_required
def transport_viewer(request):
    invitation, accessible_events, ok = _get_selected_event(request)
    if not ok or not invitation:
        from django.shortcuts import redirect
        return redirect("/dashboard/")
    transport, _ = TransportInfo.objects.get_or_create(invitation=invitation)
    hoteluri = transport.hoteluri.all()
    return render(request, "utilizator/transport_editor.html", {
        "invitation": invitation,
        "accessible_events": accessible_events,
        "transport": transport,
        "hoteluri": hoteluri,
    })


@login_required
@require_http_methods(["POST"])
def transport_save_api(request):
    inv, data, err = _get_inv_from_body(request)
    if err:
        return err
    transport, _ = TransportInfo.objects.get_or_create(invitation=inv)
    transport.shuttle_activ = bool(data.get("shuttle_activ", False))
    transport.shuttle_detalii = data.get("shuttle_detalii", "")
    transport.parcare_activ = bool(data.get("parcare_activ", False))
    transport.parcare_detalii = data.get("parcare_detalii", "")
    transport.parcare_maps_url = data.get("parcare_maps_url", "")
    transport.parcare_gratuita = bool(data.get("parcare_gratuita", True))
    parcare_locuri = data.get("parcare_locuri")
    transport.parcare_locuri = int(parcare_locuri) if parcare_locuri else None
    transport.info_general = data.get("info_general", "")
    transport.save()
    return JsonResponse({"ok": True})


@login_required
@require_http_methods(["POST"])
def hotel_create_api(request):
    inv, data, err = _get_inv_from_body(request)
    if err:
        return err
    transport, _ = TransportInfo.objects.get_or_create(invitation=inv)
    distanta = data.get("distanta_km")
    hotel = HotelRecomandat.objects.create(
        transport_info=transport,
        nume=data.get("nume", "")[:200],
        adresa=data.get("adresa", "")[:300],
        distanta_km=float(distanta) if distanta else None,
        link_rezervare=data.get("link_rezervare", ""),
        pret_estimativ=data.get("pret_estimativ", "")[:100],
        order=transport.hoteluri.count(),
    )
    return JsonResponse({
        "id": hotel.id,
        "nume": hotel.nume,
        "adresa": hotel.adresa,
        "distanta_km": str(hotel.distanta_km) if hotel.distanta_km else "",
        "link_rezervare": hotel.link_rezervare,
        "pret_estimativ": hotel.pret_estimativ,
    }, status=201)


@login_required
@require_http_methods(["DELETE"])
def hotel_edit_api(request, hotel_id):
    hotel = HotelRecomandat.objects.filter(id=hotel_id).select_related("transport_info__invitation").first()
    if not hotel:
        return JsonResponse({"error": "not found"}, status=404)
    accessible_ids = _get_accessible_events(request.user).values_list("id", flat=True)
    if hotel.transport_info.invitation_id not in accessible_ids:
        return JsonResponse({"error": "forbidden"}, status=403)
    hotel.delete()
    return JsonResponse({"ok": True})


def transport_public(request, slug_or_id):
    inv = (
        Invitatie.objects.filter(link_personalizat=slug_or_id).first()
        or Invitatie.objects.filter(id=slug_or_id).first()
    )
    if not inv:
        from django.http import Http404
        raise Http404
    transport = getattr(inv, "transport_info", None)
    hoteluri = transport.hoteluri.all() if transport else []
    return render(request, "public/transport_public.html", {
        "invitation": inv,
        "transport": transport,
        "hoteluri": hoteluri,
    })
