"""Structured data (schema.org JSON-LD) for the site."""

import json

from django.conf import settings
from django.templatetags.static import static
from django.utils.safestring import mark_safe

SITE_DESCRIPTION = (
    "YEMAN designs and builds business websites, custom web applications and "
    "management systems shaped around the way your team works."
)


def _absolute(path):
    return f"{settings.SITE_URL}{path}"


def organization_schema():
    company = settings.COMPANY
    organization = {
        "@type": "Organization",
        "@id": _absolute("/#organization"),
        "name": company["full_name"],
        "alternateName": company["name"],
        "url": _absolute("/"),
        "logo": _absolute(static("images/favicons/icon-512.png")),
        "description": SITE_DESCRIPTION,
    }

    same_as = [company[key] for key in ("linkedin", "facebook", "instagram") if company[key]]
    if same_as:
        organization["sameAs"] = same_as

    contact_point = {"@type": "ContactPoint", "contactType": "sales"}
    if company["phone"]:
        contact_point["telephone"] = company["phone"]
    if company["email"]:
        contact_point["email"] = company["email"]
    if len(contact_point) > 2:
        organization["contactPoint"] = contact_point

    address = {
        key: value
        for key, value in (
            ("streetAddress", company["address"]),
            ("addressLocality", company["city"]),
            ("addressCountry", company["country"]),
        )
        if value
    }
    if address:
        organization["address"] = {"@type": "PostalAddress", **address}

    return organization


def website_schema():
    return {
        "@type": "WebSite",
        "@id": _absolute("/#website"),
        "url": _absolute("/"),
        "name": settings.COMPANY["full_name"],
        "publisher": {"@id": _absolute("/#organization")},
    }


def organization_jsonld():
    """JSON-LD for the <head>, escaped so it is safe inside a <script>."""
    data = {"@context": "https://schema.org", "@graph": [organization_schema(), website_schema()]}
    return mark_safe(json.dumps(data, ensure_ascii=False).replace("<", "\\u003c"))
