"""
Support / knowledge base views.
"""
from django.db.models import Q
from django.shortcuts import get_object_or_404, render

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


def suport_articol(request, slug: str):
    article = get_object_or_404(SupportArticle, slug=slug, is_published=True)
    related = SupportArticle.objects.filter(
        category=article.category, is_published=True
    ).exclude(id=article.id).order_by("order")[:5]
    return render(request, "suport/articol.html", {
        "article": article,
        "related": related,
    })
