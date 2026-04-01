"""
Sitemaps pentru fioriuniti.ro — SEO
"""
from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from core.models import ArticolBlog, Invitatie


class StaticSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.8
    protocol = "https"

    def items(self):
        return [
            "home",
            "catalog",
            "preturi",
            "contact",
            "blog",
            "despre",
            "galerie_landing",
            "suport",
            "terms",
            "privacy",
        ]

    def location(self, item):
        return reverse(item)

    def priority(self, item):
        high = {"home", "catalog", "preturi", "galerie_landing"}
        low = {"terms", "privacy"}
        if item in high:
            return 1.0
        if item in low:
            return 0.3
        return 0.7


class BlogSitemap(Sitemap):
    changefreq = "monthly"
    priority = 0.7
    protocol = "https"

    def items(self):
        return ArticolBlog.objects.filter(publicat=True).order_by("-created_at")

    def lastmod(self, obj):
        return obj.updated_at

    def location(self, obj):
        return reverse("blog_articol", kwargs={"slug": obj.slug})
