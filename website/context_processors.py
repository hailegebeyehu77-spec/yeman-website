"""Template context shared by every page."""

from django.conf import settings

from .seo import organization_jsonld


def site(request):
    return {
        "site_url": settings.SITE_URL,
        "canonical_url": f"{settings.SITE_URL}{request.path}",
        "company": settings.COMPANY,
        "cloudflare_analytics_token": settings.CLOUDFLARE_WEB_ANALYTICS_TOKEN,
        "organization_jsonld": organization_jsonld(),
    }
