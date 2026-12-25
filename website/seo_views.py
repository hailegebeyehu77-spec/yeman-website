from django.conf import settings
from django.http import HttpResponse
from django.urls import reverse
from django.views.decorators.cache import cache_control
from django.views.decorators.http import require_safe


@require_safe
@cache_control(max_age=60 * 60 * 24, public=True)
def robots_txt(request):
    # The admin path is deliberately not listed: a Disallow line would only
    # tell scanners where it is.
    content = (
        "User-agent: *\n"
        "Allow: /\n"
        f"Sitemap: {settings.SITE_URL}{reverse('sitemap')}\n"
    )
    return HttpResponse(content, content_type="text/plain")
