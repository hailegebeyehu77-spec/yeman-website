from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from .portfolio import CASE_STUDIES


class YemanSitemap(Sitemap):
    protocol = "https"

    def items(self):
        return [None, *CASE_STUDIES.values()]

    def location(self, item):
        if item is None:
            return reverse("website:home")
        return reverse("website:case_study", args=[item.slug])

    def priority(self, item):
        return 1.0 if item is None else item.priority
