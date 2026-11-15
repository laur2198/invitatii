"""
Support / knowledge base views.
"""
from django.db.models import F, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_POST

from core.models import SupportArticle, SupportCategory


def suport_viewer(request):
    categories = SupportCategory.objects.prefetch_related(
        "articles"
    ).filter(articles__is_published=True).distinct().order_by("order")
    query = request.GET.get("q", "").strip()
    articles = None
    if query:
        articles = SupportArticle.objects.filter(
            is_published=True
        ).filter(
            Q(title__icontains=query) | Q(content__icontains=query)
        ).select_related("category")

    return render(request, "suport/index.html", {
        "categories": categories,
        "query": query,
        "search_results": articles,
        "SUPPORT_WHATSAPP_LINK": getattr(__import__("django.conf", fromlist=["settings"]).settings, "SUPPORT_WHATSAPP_NUMBER", ""),
    })


@require_POST
def suport_articol_rating(request, slug: str):
    """AJAX: înregistrează un vot util/inutil pentru un articol (session-based, o singură dată)."""
    article = get_object_or_404(SupportArticle, slug=slug, is_published=True)
    session_key = f"rating_{article.id}"

    if request.session.get(session_key):
        return JsonResponse({"already_voted": True,
                             "util": article.rating_util,
                             "inutil": article.rating_inutil})

    import json
    try:
        data = json.loads(request.body)
    except ValueError:  # JSON invalid
        return JsonResponse({"error": "Date invalide"}, status=400)

    value = data.get("value")
    if value == "yes":
        SupportArticle.objects.filter(pk=article.pk).update(rating_util=F("rating_util") + 1)
        article.refresh_from_db()
    elif value == "no":
        SupportArticle.objects.filter(pk=article.pk).update(rating_inutil=F("rating_inutil") + 1)
        article.refresh_from_db()
    else:
        return JsonResponse({"error": "Valoare invalidă"}, status=400)

    request.session[session_key] = value
    return JsonResponse({"ok": True, "util": article.rating_util, "inutil": article.rating_inutil})


def suport_articol(request, slug: str):
    article = get_object_or_404(SupportArticle, slug=slug, is_published=True)
    related = SupportArticle.objects.filter(
        category=article.category, is_published=True
    ).exclude(id=article.id).order_by("order")[:5]
    return render(request, "suport/articol.html", {
        "article": article,
        "related": related,
    })
