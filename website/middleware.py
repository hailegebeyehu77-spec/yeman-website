"""Middleware for the public website.

* ``CanonicalHostRedirectMiddleware``: one public hostname for the site.
* ``SecurityHeadersMiddleware``: Content-Security-Policy and
  Permissions-Policy on every response.
* ``AdminLoginThrottleMiddleware``: slows down password guessing against
  the admin sign-in form.
"""

from django.conf import settings
from django.http import HttpResponse, HttpResponsePermanentRedirect

from .network import get_client_ip
from .ratelimit import register_attempt


def build_csp(policy):
    """Serialise a ``{directive: [sources]}`` mapping into a header value."""
    parts = []
    for directive, sources in policy.items():
        parts.append(f"{directive} {' '.join(sources)}" if sources else directive)
    return "; ".join(parts)


class CanonicalHostRedirectMiddleware:
    """Send requests for *.onrender.com or www to the canonical SITE_URL."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        canonical_host = settings.CANONICAL_HOST
        if (
            settings.CANONICAL_HOST_REDIRECT
            and canonical_host
            and request.path not in settings.CANONICAL_HOST_EXEMPT_PATHS
        ):
            host = request.get_host().rsplit(":", 1)[0].lower()
            if host != canonical_host:
                return HttpResponsePermanentRedirect(
                    f"{settings.SITE_URL}{request.get_full_path()}"
                )
        return self.get_response(request)


class SecurityHeadersMiddleware:
    """Add CSP and Permissions-Policy headers unless a view already did."""

    def __init__(self, get_response):
        self.get_response = get_response
        self.public_csp = build_csp(settings.CONTENT_SECURITY_POLICY)
        self.admin_csp = build_csp(settings.ADMIN_CONTENT_SECURITY_POLICY)
        self.admin_prefix = f"/{settings.ADMIN_URL_PATH}"

    def __call__(self, request):
        response = self.get_response(request)
        if request.path.startswith(settings.STATIC_URL):
            return response

        # Django's technical error pages (DEBUG only) use inline assets.
        debug_error_page = settings.DEBUG and response.status_code >= 400

        if "Content-Security-Policy" not in response and not debug_error_page:
            is_admin = request.path.startswith(self.admin_prefix)
            response["Content-Security-Policy"] = self.admin_csp if is_admin else self.public_csp

        if settings.PERMISSIONS_POLICY and "Permissions-Policy" not in response:
            response["Permissions-Policy"] = settings.PERMISSIONS_POLICY

        return response


class AdminLoginThrottleMiddleware:
    """Answer 429 after too many POSTs to the admin login from one address."""

    def __init__(self, get_response):
        self.get_response = get_response
        self.login_path = f"/{settings.ADMIN_URL_PATH}login/"

    def __call__(self, request):
        if request.method == "POST" and request.path == self.login_path:
            attempts = register_attempt(
                "admin-login",
                get_client_ip(request),
                settings.ADMIN_LOGIN_WINDOW_SECONDS,
            )
            if attempts > settings.ADMIN_LOGIN_MAX_ATTEMPTS:
                response = HttpResponse(
                    "Too many sign-in attempts. Please try again later.",
                    status=429,
                    content_type="text/plain",
                )
                response["Retry-After"] = str(settings.ADMIN_LOGIN_WINDOW_SECONDS)
                return response
        return self.get_response(request)
