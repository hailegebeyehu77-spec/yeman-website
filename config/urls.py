"""URL configuration for the YEMAN website."""

from django.conf import settings
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import include, path

from website import views
from website.seo_views import robots_txt
from website.sitemaps import YemanSitemap

admin.site.site_header = "YEMAN administration"
admin.site.site_title = "YEMAN admin"
admin.site.index_title = "Website management"

urlpatterns = [
    path(settings.ADMIN_URL_PATH, admin.site.urls),
    path("healthz/", views.healthz, name="healthz"),
    path("favicon.ico", views.favicon, name="favicon"),
    path("site.webmanifest", views.webmanifest, name="webmanifest"),
    path("sitemap.xml", sitemap, {"sitemaps": {"pages": YemanSitemap}}, name="sitemap"),
    path("robots.txt", robots_txt, name="robots_txt"),
    path("", include("website.urls")),
]

handler404 = "website.views.page_not_found"
handler500 = "website.views.server_error"
