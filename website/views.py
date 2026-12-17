"""Public website views, including the YEMAN contact form."""

import json
import logging
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from django.conf import settings
from django.contrib import messages
from django.core.cache import cache
from django.http import HttpResponseRedirect
from django.shortcuts import render
from django.template.loader import render_to_string
from django.urls import reverse

from .forms import ContactMessageForm

logger = logging.getLogger(__name__)


RESEND_EMAILS_ENDPOINT = "https://api.resend.com/emails"


def send_resend_email(*, to_email, subject, text_body, html_body, reply_to=None):
    """Send one transactional email through Resend's HTTPS API.

    Returns True when Resend accepts the request, otherwise False.
    The API key is read from Django settings and is never logged.
    """
    api_key = getattr(settings, "RESEND_API_KEY", "")
    from_email = getattr(settings, "RESEND_FROM_EMAIL", "")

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
            "User-Agent": "YEMAN-Website/1.0",
        },
        method="POST",
    )

    try:
        with urlopen(request, timeout=10) as response:
            response_body = response.read().decode("utf-8", errors="replace")

            if 200 <= response.status < 300:
                try:
                    response_data = json.loads(response_body)
                except json.JSONDecodeError:
                    response_data = {}

                logger.info(
                    "Resend accepted an email request. Email ID: %s",
                    response_data.get("id", "not provided"),
                )
                return True

            logger.error(
                "Resend returned an unexpected HTTP status: %s",
                response.status,
            )
            return False

    except HTTPError as error:
        error_body = error.read().decode("utf-8", errors="replace")
        logger.error(
            "Resend rejected an email request (HTTP %s): %s",
            error.code,
            error_body,
        )
    except URLError as error:
        logger.error("Could not connect to Resend: %s", error.reason)
    except TimeoutError:
        logger.error("The request to Resend timed out.")
    except Exception:
        logger.exception("Unexpected error while sending email through Resend.")

    return False


def home(request):
    if request.method == "POST":
        contact_form = ContactMessageForm(request.POST)

        if contact_form.is_valid():
            # Identify the client IP address.
            client_ip = request.META.get("REMOTE_ADDR", "unknown")

            # Create a unique cache key.
            cache_key = f"yeman_contact_{client_ip}"

            # Start a 15-minute counter only if one does not exist.
            cache.add(cache_key, 0, timeout=15 * 60)

            # Increment the counter without resetting its expiration.
            try:
                attempts = cache.incr(cache_key)
            except ValueError:
                # Handle the unlikely case where the cache key expired.
                cache.add(cache_key, 0, timeout=15 * 60)
                attempts = cache.incr(cache_key)

            # Allow only five valid submissions in this window.
            if attempts > 5:
                contact_form.add_error(
                    None,
                    "Too many submissions. Please try again in 15 minutes.",
                )
            else:
                # Save the inquiry first. Email delivery must not erase it.
                contact_message = contact_form.save()

                # =================================
                # 1. SEND NOTIFICATION TO YEMAN
                # =================================
                try:
                    text_body = (
                        "New customer inquiry received through YEMAN.\n\n"
                        f"Full Name: {contact_message.name}\n"
                        f"Email: {contact_message.email}\n"
                        f"Subject: {contact_message.subject}\n"
                        f"Received: {contact_message.created_at}\n\n"
                        "Project Description:\n"
                        f"{contact_message.message}\n"
                    )

                    html_body = render_to_string(
                        "website/emails/contact_notification.html",
                        {"contact": contact_message},
                    )

                    send_resend_email(
                        to_email=settings.CONTACT_NOTIFICATION_EMAIL,
                        subject=f"New YEMAN Inquiry: {contact_message.subject}",
                        text_body=text_body,
                        html_body=html_body,
                        reply_to=contact_message.email,
                    )

                except Exception:
                    logger.exception("YEMAN notification email failed.")

                # =================================
                # 2. SEND CONFIRMATION TO CUSTOMER
                # =================================
                try:
                    customer_text = (
                        f"Hello {contact_message.name},\n\n"
                        "Thank you for contacting YEMAN.\n"
                        "We have successfully received your inquiry.\n\n"
                        f"Subject: {contact_message.subject}\n\n"
                        "Our team will review your request and get back to you.\n\n"
                        "Best regards,\n"
                        "YEMAN Software Technology Company"
                    )

                    customer_html = render_to_string(
                        "website/emails/contact_confirmation.html",
                        {"contact": contact_message},
                    )

                    send_resend_email(
                        to_email=contact_message.email,
                        subject="Thank You for Contacting YEMAN!",
                        text_body=customer_text,
                        html_body=customer_html,
                        reply_to=settings.CONTACT_NOTIFICATION_EMAIL,
                    )

                except Exception:
                    logger.exception("YEMAN customer confirmation email failed.")

                # The inquiry is saved even if an email provider is temporarily
                # unavailable, so the success message accurately confirms receipt.
                messages.success(
                    request,
                    "Thank you! Your inquiry has been received successfully.",
                )

                return HttpResponseRedirect(
                    reverse("website:home") + "#contact"
                )

    else:
        contact_form = ContactMessageForm()

    context = {
        "company_name": "YEMAN",
        "tagline": "Technology That Solves Real Business Problems.",
        "description": (
            "We develop practical software solutions "
            "that help businesses manage their operations."
        ),
        "services": [
            "Web Development",
            "Business Software",
            "Reporting Systems",
            "Software Maintenance",
        ],
        "contact_form": contact_form,
    }

    return render(request, "website/home.html", context)


def steam_project(request):
    return render(request, "website/steam_project.html")


def about(request):
    context = {
        "company_name": "YEMAN",
        "mission": (
            "To develop reliable software solutions "
            "that help businesses improve their operations."
        ),
    }

    return render(request, "website/about.html", context)
