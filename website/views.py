
# Python standard library
import logging

# Django imports
from django.conf import settings
from django.contrib import messages
from django.core.mail import EmailMultiAlternatives
from django.http import HttpResponseRedirect
from django.shortcuts import render
from django.template.loader import render_to_string
from django.urls import reverse

# Local application imports
from .forms import ContactMessageForm
from django.core.cache import cache

logger = logging.getLogger(__name__)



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
                    "Too many submissions. Please try again in 15 minutes."
               )

            else:

                # Keep your existing save and email notification code here.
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
                        {"contact": contact_message}
                    )

                    email = EmailMultiAlternatives(
                        subject=f"New YEMAN Inquiry: {contact_message.subject}",
                        body=text_body,
                        from_email=settings.DEFAULT_FROM_EMAIL,
                        to=[settings.CONTACT_NOTIFICATION_EMAIL],
                        reply_to=[contact_message.email],
                    )

                    email.attach_alternative(
                        html_body,
                        "text/html"
                    )

                    email.send(fail_silently=False)

                except Exception:

                    logger.exception(
                        "YEMAN notification email failed."
                    )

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
                        {"contact": contact_message}
                    )

                    customer_email = EmailMultiAlternatives(
                        subject="Thank You for Contacting YEMAN!",
                        body=customer_text,
                        from_email=settings.DEFAULT_FROM_EMAIL,
                        to=[contact_message.email],
                        reply_to=[settings.CONTACT_NOTIFICATION_EMAIL],
                    )

                    customer_email.attach_alternative(
                        customer_html,
                        "text/html"
                    )

                    customer_email.send(fail_silently=False)

                except Exception:

                    logger.exception(
                        "YEMAN customer confirmation email failed."
                    )

                # =================================
                # 3. SUCCESS MESSAGE AND REDIRECT
                # =================================

                messages.success(
                    request,
                    "Thank you! Your inquiry has been received successfully."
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

    return render(
        request,
        "website/home.html",
        context
    )



def steam_project(request):

    return render(
        request,
        "website/steam_project.html"
    )


def about(request):

    context = {
        "company_name": "YEMAN",
        "mission": (
            "To develop reliable software solutions "
            "that help businesses improve their operations."
        ),
    }

    return render(
        request,
        "website/about.html",
        context
    )
