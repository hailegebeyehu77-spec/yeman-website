from django.urls import path

from . import views

app_name = "website"

urlpatterns = [
    path("", views.home, name="home"),
    path("portfolio/<slug:slug>/", views.case_study, name="case_study"),
    # Kept for old links and search results; redirects to the About section.
    path("about/", views.about, name="about"),
]
