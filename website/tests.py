"""Tests for the public website: pages, headers, redirects and the contact form."""

import re
from unittest.mock import patch

from django.conf import settings
from django.contrib.staticfiles import finders
from django.core.cache import cache
from django.test import Client, RequestFactory, TestCase, override_settings
from django.urls import reverse

from .models import ContactMessage
from .network import get_client_ip
from .portfolio import CASE_STUDIES

PLAIN_STATIC = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}

VALID_ENQUIRY = {
    "name": "Test Person",
    "email": "test@example.com",
    "subject": "A new website",
    "message": "We need a website for our shop.",
    "website": "",
}


@override_settings(
    STORAGES=PLAIN_STATIC,
    SECURE_SSL_REDIRECT=False,
    CANONICAL_HOST_REDIRECT=False,
    RESEND_API_KEY="",
)
class WebsiteTestCase(TestCase):
    def setUp(self):
        cache.clear()


class PageTests(WebsiteTestCase):
    def test_home_renders(self):
        response = self.client.get(reverse("website:home"))
        self.assertEqual(response.status_code, 200)
        # The headline is split into words so each can arrive on its own.
        self.assertContains(response, 'class="hero__word hero__word--1">Make<')
        self.assertContains(response, 'class="hero__word hero__word--6">run.<')
        self.assertContains(response, 'id="contact"')
        self.assertContains(response, "application/ld+json")
        self.assertContains(response, '"@type": "Organization"')
        self.assertContains(response, '<link rel="canonical" href="https://yemantechnology.com/">', html=False)

    def test_work_cards_show_recordings_with_posters(self):
        response = self.client.get(reverse("website:home"))
        # One recording per Work card, plus the featured one in the hero.
        self.assertContains(response, "data-video-toggle", count=len(CASE_STUDIES) + 1)
        for case in CASE_STUDIES.values():
            with self.subTest(case=case.slug):
                self.assertTrue(case.hero.video, "the homepage card needs a recording")
                self.assertContains(response, f'poster="{settings.STATIC_URL}{case.hero.poster_src}"')
                self.assertContains(response, f'<source src="{settings.STATIC_URL}{case.hero.video_src}" type="video/mp4">')
                self.assertContains(response, f'data-video-hd="{settings.STATIC_URL}{case.hero.video_hd_src}"')
                for path in (case.hero.video_src, case.hero.video_hd_src, case.hero.poster_src, case.hero.src_1600):
                    self.assertTrue(finders.find(path), f"missing static file {path}")

    def test_gallery_screenshots_exist_at_every_size(self):
        for case in CASE_STUDIES.values():
            for screen in case.screens:
                for path in (screen.src_960, screen.src_1600, screen.src_3200):
                    with self.subTest(case=case.slug, path=path):
                        self.assertTrue(finders.find(path), f"missing static file {path}")

    def test_hero_plays_the_featured_recording_and_links_the_case_study(self):
        featured = next(iter(CASE_STUDIES.values()))
        response = self.client.get(reverse("website:home"))
        self.assertContains(response, "data-hero-recording")
        self.assertContains(response, 'class="hero__word hero__word--1"')
        self.assertContains(response, f'href="{reverse("website:case_study", args=[featured.slug])}"')
        self.assertContains(
            response,
            f'<link rel="preload" as="image" href="{settings.STATIC_URL}{featured.hero.poster_src}" fetchpriority="high">',
            html=False,
        )

    def test_proof_strip_states_facts(self):
        response = self.client.get(reverse("website:home"))
        self.assertContains(response, 'aria-label="YEMAN in numbers"')
        self.assertContains(response, f'<strong class="proof__figure">{len(CASE_STUDIES)}</strong>')
        self.assertContains(response, "Addis Ababa")

    def test_interface_tiles_exist(self):
        """Every tile picture referenced on the homepage and the case studies is a real file."""
        pages = [reverse("website:home")]
        pages += [reverse("website:case_study", args=[slug]) for slug in CASE_STUDIES]
        referenced = set()
        for url in pages:
            html = self.client.get(url).content.decode()
            referenced.update(re.findall(r"images/portfolio/tiles/[\w-]+\.webp", html))
        self.assertGreaterEqual(len(referenced), 8)
        for path in sorted(referenced):
            with self.subTest(path=path):
                self.assertTrue(finders.find(path), f"missing static file {path}")

    def test_case_study_highlights_open_gallery_slides(self):
        for case in CASE_STUDIES.values():
            response = self.client.get(reverse("website:case_study", args=[case.slug]))
            with self.subTest(case=case.slug):
                self.assertTrue(case.highlights)
                self.assertContains(response, 'id="highlights-title"')
                self.assertContains(response, "data-slide=", count=len(case.highlights))
                for tile in case.highlights:
                    self.assertLess(tile.slide, len(case.screens))

    def test_home_accepts_head_requests(self):
        self.assertEqual(self.client.head(reverse("website:home")).status_code, 200)

    def test_case_studies_render_with_one_set_of_gallery_controls(self):
        for case in CASE_STUDIES.values():
            with self.subTest(case=case.slug):
                response = self.client.get(reverse("website:case_study", args=[case.slug]))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, case.name)
                self.assertContains(response, "data-gallery-next", count=1)
                self.assertContains(response, "data-gallery-prev", count=1)
                self.assertContains(response, "data-gallery-slide", count=len(case.screens))

    def test_case_studies_are_linked_from_the_homepage_and_each_other(self):
        home = self.client.get(reverse("website:home"))
        self.assertContains(home, "/portfolio/steam-erp/")
        self.assertContains(home, "/portfolio/steam-management-system/")
        erp = self.client.get("/portfolio/steam-erp/")
        self.assertContains(erp, 'href="/portfolio/steam-management-system/"')
        older = self.client.get("/portfolio/steam-management-system/")
        self.assertContains(older, 'href="/portfolio/steam-erp/"')

    def test_unknown_case_study_uses_the_branded_404(self):
        response = self.client.get("/portfolio/no-such-project/")
        self.assertEqual(response.status_code, 404)
        self.assertContains(response, "We can't find that page.", status_code=404)

    def test_old_about_page_redirects_to_about_section(self):
        response = self.client.get("/about/")
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response["Location"], "/#about")

    def test_unknown_page_uses_branded_404(self):
        response = self.client.get("/no-such-page/")
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, "404.html")
        self.assertContains(response, "We can't find that page.", status_code=404)

    def test_contact_channels_only_render_when_configured(self):
        response = self.client.get(reverse("website:home"))
        self.assertNotContains(response, 'href="tel:')

        company = {
            **settings.COMPANY,
            "phone": "+251911000000",
            "phone_display": "0911 000 000",
            "has_direct_contact": True,
        }
        with override_settings(COMPANY=company):
            response = self.client.get(reverse("website:home"))
        self.assertContains(response, 'href="tel:+251911000000"')
        self.assertContains(response, "0911 000 000")


class ServiceEndpointTests(WebsiteTestCase):
    def test_healthz(self):
        response = self.client.get("/healthz/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b"ok")
        self.assertIn("no-store", response["Cache-Control"])

    def test_favicon_redirects_to_static_icon(self):
        response = self.client.get("/favicon.ico")
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response["Location"].endswith("favicons/favicon.ico"))

    def test_webmanifest(self):
        response = self.client.get("/site.webmanifest")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/manifest+json")
        data = response.json()
        self.assertEqual(data["short_name"], "YEMAN")
        self.assertEqual(len(data["icons"]), 3)

    def test_robots_points_at_sitemap_and_hides_admin(self):
        response = self.client.get("/robots.txt")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, f"Sitemap: {settings.SITE_URL}/sitemap.xml")
        self.assertNotContains(response, "admin")

    def test_sitemap_lists_public_pages_only(self):
        response = self.client.get("/sitemap.xml")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "/portfolio/steam-erp/")
        self.assertContains(response, "/portfolio/steam-management-system/")
        self.assertNotContains(response, "/about/")


class SecurityHeaderTests(WebsiteTestCase):
    def test_public_pages_get_a_strict_csp_and_permissions_policy(self):
        response = self.client.get(reverse("website:home"))
        csp = response["Content-Security-Policy"]
        self.assertIn("default-src 'self'", csp)
        self.assertIn("frame-ancestors 'none'", csp)
        self.assertNotIn("unsafe-inline", csp)
        self.assertIn("camera=()", response["Permissions-Policy"])
        self.assertEqual(response["X-Frame-Options"], "DENY")
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")
        self.assertEqual(response["Referrer-Policy"], "strict-origin-when-cross-origin")

    def test_admin_pages_allow_inline_styles(self):
        response = self.client.get(reverse("admin:login"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("'unsafe-inline'", response["Content-Security-Policy"])

    @override_settings(SECURE_HSTS_SECONDS=3600)
    def test_hsts_is_sent_over_https(self):
        response = self.client.get(reverse("website:home"), secure=True)
        self.assertEqual(response["Strict-Transport-Security"], "max-age=3600")

    def test_admin_lives_at_the_configured_path(self):
        self.assertEqual(reverse("admin:index"), "/" + settings.ADMIN_URL_PATH)


@override_settings(
    CANONICAL_HOST_REDIRECT=True,
    ALLOWED_HOSTS=["testserver", "yemantechnology.com", "www.yemantechnology.com", "yeman-website.onrender.com"],
)
class CanonicalHostTests(WebsiteTestCase):
    def test_render_hostname_redirects_to_the_canonical_host(self):
        response = self.client.get("/portfolio/steam-management-system/?utm=x", HTTP_HOST="yeman-website.onrender.com")
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response["Location"], "https://yemantechnology.com/portfolio/steam-management-system/?utm=x")

    def test_www_redirects_to_the_apex(self):
        response = self.client.get("/", HTTP_HOST="www.yemantechnology.com")
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response["Location"], "https://yemantechnology.com/")

    def test_canonical_host_is_served(self):
        response = self.client.get("/", HTTP_HOST="yemantechnology.com")
        self.assertEqual(response.status_code, 200)

    def test_health_check_is_exempt(self):
        response = self.client.get("/healthz/", HTTP_HOST="yeman-website.onrender.com")
        self.assertEqual(response.status_code, 200)


class ClientIpTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()

    def test_prefers_proxy_headers_over_remote_addr(self):
        request = self.factory.get("/", REMOTE_ADDR="10.0.0.1", HTTP_X_FORWARDED_FOR="203.0.113.9, 10.0.0.2")
        self.assertEqual(get_client_ip(request), "203.0.113.9")

        request = self.factory.get("/", REMOTE_ADDR="10.0.0.1", HTTP_CF_CONNECTING_IP="198.51.100.4")
        self.assertEqual(get_client_ip(request), "198.51.100.4")

    def test_falls_back_to_remote_addr(self):
        request = self.factory.get("/", REMOTE_ADDR="10.0.0.1")
        self.assertEqual(get_client_ip(request), "10.0.0.1")


class ContactFormTests(WebsiteTestCase):
    def post(self, data=None, ip="203.0.113.1", **extra):
        return self.client.post(
            reverse("website:home"),
            data or VALID_ENQUIRY,
            HTTP_X_FORWARDED_FOR=ip,
            **extra,
        )

    def test_valid_enquiry_is_saved_emailed_and_redirected(self):
        with patch("website.views.send_resend_email", return_value=True) as send:
            response = self.post()
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "/#contact")
        self.assertEqual(ContactMessage.objects.count(), 1)
        self.assertEqual(send.call_count, 2)
        recipients = {call.kwargs["to_email"] for call in send.call_args_list}
        self.assertIn("test@example.com", recipients)

        follow = self.client.get(reverse("website:home"))
        self.assertContains(follow, "Your enquiry has been received")

    def test_enquiry_is_kept_when_email_fails(self):
        with patch("website.views.send_resend_email", side_effect=RuntimeError("boom")):
            response = self.post()
        self.assertEqual(response.status_code, 302)
        self.assertEqual(ContactMessage.objects.count(), 1)

    def test_honeypot_rejects_bots(self):
        with patch("website.views.send_resend_email") as send:
            response = self.post({**VALID_ENQUIRY, "website": "http://spam.example"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(ContactMessage.objects.count(), 0)
        send.assert_not_called()

    def test_missing_fields_show_errors(self):
        response = self.post({**VALID_ENQUIRY, "email": "not-an-email", "message": ""})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "field--error")
        self.assertEqual(ContactMessage.objects.count(), 0)

    @override_settings(CONTACT_FORM_MAX_SUBMISSIONS=2)
    def test_rate_limit_is_per_visitor_ip(self):
        with patch("website.views.send_resend_email", return_value=True):
            self.assertEqual(self.post(ip="203.0.113.1").status_code, 302)
            self.assertEqual(self.post(ip="203.0.113.1").status_code, 302)
            blocked = self.post(ip="203.0.113.1")
            self.assertEqual(blocked.status_code, 200)
            self.assertContains(blocked, "Too many messages")
            self.assertEqual(ContactMessage.objects.count(), 2)

            # Another visitor behind the same proxy is not affected.
            self.assertEqual(self.post(ip="203.0.113.2").status_code, 302)
            self.assertEqual(ContactMessage.objects.count(), 3)


class AdminLoginThrottleTests(WebsiteTestCase):
    @override_settings(ADMIN_LOGIN_MAX_ATTEMPTS=3)
    def test_repeated_failed_logins_are_throttled(self):
        client = Client(HTTP_X_FORWARDED_FOR="203.0.113.7")
        url = reverse("admin:login")
        for _ in range(3):
            response = client.post(url, {"username": "nobody", "password": "wrong-password-123"})
            self.assertEqual(response.status_code, 200)
        response = client.post(url, {"username": "nobody", "password": "wrong-password-123"})
        self.assertEqual(response.status_code, 429)
        self.assertIn("Retry-After", response)

        # A different visitor still gets the form.
        other = Client(HTTP_X_FORWARDED_FOR="203.0.113.8")
        self.assertEqual(other.post(url, {"username": "nobody", "password": "wrong-password-123"}).status_code, 200)
