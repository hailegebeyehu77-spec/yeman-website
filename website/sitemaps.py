from django.contrib.sitemaps import Sitemap
from django.urls import reverse


class YemanSitemap(Sitemap):

    def items(self):
        return [
            "website:home",
            "website:steam_project",
            "website:about",
        ]

    def location(self, item):
        return reverse(item)

    def priority(self, item):
        priorities = {
            "website:home": 1.0,
            "website:steam_project": 0.8,
            "website:about": 0.6,
        }

        return priorities[item]