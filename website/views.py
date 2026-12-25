"""Public website views: the pages, the contact form and small service endpoints."""

import json
import logging
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from django.conf import settings
from django.contrib import messages
from django.http import (
    HttpResponse,
    HttpResponsePermanentRedirect,
    HttpResponseRedirect,
    HttpResponseServerError,
    JsonResponse,
)
from django.shortcuts import render
from django.template.loader import render_to_string
from django.templatetags.static import static
from django.urls import reverse
from django.views.decorators.cache import cache_control, never_cache
from django.views.decorators.http import require_http_methods, require_safe

from .forms import ContactMessageForm
from .network import get_client_ip
from .ratelimit import register_attempt

logger = logging.getLogger(__name__)

RESEND_EMAILS_ENDPOINT = "https://api.resend.com/emails"

HOME_TITLE = "YEMAN | Software That Works Around Your Business"
HOME_DESCRIPTION = (
    "YEMAN designs and develops business websites, custom web applications and "
    "management systems shaped around the way your business works."
)
CASE_STUDY_TITLE = "Steam Management System case study | YEMAN"
CASE_STUDY_DESCRIPTION = (
    "How YEMAN built a private business management system for ADDIS IMPORT PLC: "
    "projects, customers, payments, inventory and role-based access in one web application."
)


# ---------------------------------------------------------------------------
# Email
# ---------------------------------------------------------------------------


def send_resend_email(*, to_email, subject, text_body, html_body, reply_to=None):
    """Send one transactional email through Resend's HTTPS API.

    Returns True when Resend accepts the request, otherwise False.
    The API key is read from Django settings and is never logged.
    """
    api_key = settings.RESEND_API_KEY
    from_email = settings.RESEND_FROM_EMAIL

    if not api_key:
        logger.error("RESEND_API_KEY is not configured; email was not sent.")
        return False
    if not from_email:
        logger.error("RESEND_FROM_EMAIL is not configured; email was not sent.")
        return False
    if not to_email:
        logger.error("Email recipient is not configured; email was not sent.")
        return False

    payload = {
        "from": from_email,
        "to": [to_email],
        "subject": subject,
        "text": text_body,
        "html": html_body,
    }
    if reply_to:
        payload["reply_to"] = [reply_to]

    request = Request(
        RESEND_EMAILS_ENDPOINT,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "YEMAN-Website/2.0",
        },
        method="POST",
    )

    try:
        with urlopen(request, timeout=10) as response:
            body = response.read().decode("utf-8", errors="replace")
            if 200 <= response.status < 300:
                try:
                    email_id = json.loads(body).get("id", "not provided")
                except json.JSONDecodeError:
                    email_id = "not provided"
                logger.info("Resend accepted an email request. Email ID: %s", email_id)
                return True
            logger.error("Resend returned an unexpected HTTP status: %s", response.status)
            return False
    except HTTPError as error:
        logger.error(
            "Resend rejected an email request (HTTP %s): %s",
            error.code,
            error.read().decode("utf-8", errors="replace"),
        )
    except URLError as error:
        logger.error("Could not connect to Resend: %s", error.reason)
    except TimeoutError:
        logger.error("The request to Resend timed out.")
    except Exception:
        logger.exception("Unexpected error while sending email through Resend.")
    return False


def notify_team(contact_message):
    text_body = (
        "New enquiry received through the YEMAN website.\n\n"
        f"Full name: {contact_message.name}\n"
        f"Email: {contact_message.email}\n"
        f"Subject: {contact_message.subject}\n"
        f"Received: {contact_message.created_at:%d %B %Y, %H:%M}\n\n"
        "Message:\n"
        f"{contact_message.message}\n"
    )
    html_body = render_to_string(
        "website/emails/contact_notification.html", {"contact": contact_message}
    )
    return send_resend_email(
        to_email=settings.CONTACT_NOTIFICATION_EMAIL,
        subject=f"New YEMAN enquiry: {contact_message.subject}",
        text_body=text_body,
        html_body=html_body,
        reply_to=contact_message.email,
    )


def confirm_to_customer(contact_message):
    text_body = (
        f"Hello {contact_message.name},\n\n"
        "Thank you for contacting YEMAN. We have received your enquiry.\n\n"
        f"Subject: {contact_message.subject}\n\n"
        "We will review it and get back to you shortly.\n\n"
        "Best regards,\n"
        "YEMAN Software Technology Company"
    )
    html_body = render_to_string(
        "website/emails/contact_confirmation.html", {"contact": contact_message}
    )
    return send_resend_email(
        to_email=contact_message.email,
        subject="Thank you for contacting YEMAN",
        text_body=text_body,
        html_body=html_body,
        reply_to=settings.CONTACT_NOTIFICATION_EMAIL or None,
    )


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------


@require_http_methods(["GET", "HEAD", "POST"])
def home(request):
    if request.method == "POST":
        form = ContactMessageForm(request.POST)
        if form.is_valid():
            attempts = register_attempt(
                "contact-form",
                get_client_ip(request),
                settings.CONTACT_FORM_WINDOW_SECONDS,
            )
            if attempts > settings.CONTACT_FORM_MAX_SUBMISSIONS:
                form.add_error(
                    None,
                    "Too many messages were sent from your connection. "
                    "Please try again in a few minutes.",
                )
            else:
                # Save first: the enquiry must survive an email outage.
                contact_message = form.save()
                for send in (notify_team, confirm_to_customer):
                    try:
                        send(contact_message)
                    except Exception:
                        logger.exception("%s failed for enquiry %s.", send.__name__, contact_message.pk)
                messages.success(
                    request,
                    "Thank you. Your enquiry has been received and we will get back to you shortly.",
                )
                return HttpResponseRedirect(reverse("website:home") + "#contact")
    else:
        form = ContactMessageForm()

    return render(
        request,
        "website/home.html",
        {
            "page_title": HOME_TITLE,
            "page_description": HOME_DESCRIPTION,
            "contact_form": form,
            "preload_hero": True,
        },
    )


@require_safe
def steam_project(request):
    return render(
        request,
        "website/steam_project.html",
        {
            "page_title": CASE_STUDY_TITLE,
            "page_description": CASE_STUDY_DESCRIPTION,
        },
    )


@require_safe
def about(request):
    """The old stand-alone About page now lives on the homepage."""
    return HttpResponsePermanentRedirect(reverse("website:home") + "#about")


# ---------------------------------------------------------------------------
# Service endpoints
# ---------------------------------------------------------------------------


@require_safe
@never_cache
def healthz(request):
    """Liveness probe for Render. Deliberately touches neither DB nor cache."""
    return HttpResponse("ok", content_type="text/plain")


@require_safe
def favicon(request):
    return HttpResponseRedirect(static("images/favicons/favicon.ico"))


@require_safe
@cache_control(max_age=60 * 60 * 24, public=True)
def webmanifest(request):
    company = settings.COMPANY
    data = {
        "name": company["full_name"],
        "short_name": company["name"],
        "description": HOME_DESCRIPTION,
        "start_url": "/",
        "display": "minimal-ui",
        "background_color": "#ffffff",
        "theme_color": "#07102d",
        "icons": [
            {"src": static("images/favicons/icon-192.png"), "sizes": "192x192", "type": "image/png"},
            {"src": static("images/favicons/icon-512.png"), "sizes": "512x512", "type": "image/png"},
            {
                "src": static("images/favicons/icon-512-maskable.png"),
                "sizes": "512x512",
                "type": "image/png",
                "purpose": "maskable",
            },
        ],
    }
    return JsonResponse(data, content_type="application/manifest+json")


# ---------------------------------------------------------------------------
# Error pages
# ---------------------------------------------------------------------------


def page_not_found(request, exception=None):
    return render(request, "404.html", {"page_title": "Page not found | YEMAN"}, status=404)


def server_error(request):
    try:
        return render(request, "500.html", {"page_title": "Something went wrong | YEMAN"}, status=500)
    except Exception:
        logger.exception("Rendering the 500 page failed.")
        return HttpResponseServerError(
            "Something went wrong on our side. Please try again in a moment.",
            content_type="text/plain",
        )
