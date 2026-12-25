from django.urls import path

from . import views

app_name = "website"

urlpatterns = [
    path("", views.home, name="home"),
    path("portfolio/steam-management-system/", views.steam_project, name="steam_project"),
    # Kept for old links and search results; redirects to the About section.
    path("about/", views.about, name="about"),
]
