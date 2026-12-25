from django.contrib.sitemaps import Sitemap
from django.urls import reverse


class YemanSitemap(Sitemap):
    protocol = "https"
    priorities = {
        "website:home": 1.0,
        "website:steam_project": 0.8,
    }

    def items(self):
        return list(self.priorities)

    def location(self, item):
        return reverse(item)

    def priority(self, item):
        return self.priorities[item]
