"""
Public-facing pages: home, terms, privacy, contact.
"""

from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_POST

from core.models import ArticolBlog, GalleryMedia, Invitatie
from core.services.contact import date_din_cerere, salveaza_si_anunta, valideaza
from core.services.limite import MESAJ_LIMITA, contact_limitat
from core.services.turnstile import MESAJ as MESAJ_TURNSTILE
from core.services.turnstile import turnstile_valid


def galerie_landing(request):
    total_photos = GalleryMedia.objects.filter(media_type="photo").count()
    return render(request, "public/galerie_landing.html", {"total_photos": total_photos})


def despre_viewer(request):
    return render(request, "public/despre.html")


def blog_viewer(request):
    cat = request.GET.get("cat", "")
    qs = ArticolBlog.objects.filter(publicat=True)
    if cat:
        qs = qs.filter(categorie=cat)
    featured = qs.filter(featured=True).first()
    articole = qs.exclude(pk=featured.pk) if featured else qs
    return render(request, "public/blog.html", {
        "articole": articole,
        "featured": featured,
        "cat_activa": cat,
    })


def blog_articol_viewer(request, slug):
    from django.shortcuts import get_object_or_404
    articol = get_object_or_404(ArticolBlog, slug=slug, publicat=True)
    recente = ArticolBlog.objects.filter(publicat=True).exclude(pk=articol.pk)[:3]
    return render(request, "public/blog_articol.html", {
        "articol": articol,
        "recente": recente,
    })


def home_viewer(request):
    total_events  = Invitatie.objects.count()
    total_photos  = GalleryMedia.objects.filter(media_type="photo").count()
    return render(request, "index.html", {
        "total_events": total_events,
        "total_photos": total_photos,
    })


def terms_viewer(request):
    return render(request, "legal/terms.html")


def privacy_viewer(request):
    return render(request, "legal/privacy.html")


def contact_viewer(request):
    return render(request, "contact.html")


@require_POST
def contact_submit_api(request):
    if contact_limitat(request):  # 5/oră/IP
        return JsonResponse({"errors": {"__all__": MESAJ_LIMITA}}, status=429)
    if not turnstile_valid(request):
        return JsonResponse({"errors": {"__all__": MESAJ_TURNSTILE}}, status=400)
    date = date_din_cerere(request)
    if date is None:
        return JsonResponse({"errors": {"__all__": "Datele trimise nu sunt valide."}}, status=400)
    if date["website"]:  # honeypot: roboții completează câmpul ascuns
        return JsonResponse({"ok": True})
    curate, erori = valideaza(date)
    if erori:
        return JsonResponse({"errors": erori}, status=400)
    cerere = salveaza_si_anunta(curate, request)
    return JsonResponse({"ok": True, "id": str(cerere.id)})
