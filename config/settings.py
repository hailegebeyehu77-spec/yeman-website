"""Django settings for the YEMAN website (yemantechnology.com).

Everything environment-specific comes from environment variables, loaded
from a local ``.env`` file in development. ``.env.example`` documents every
variable this file reads.
"""

import os
from pathlib import Path
from urllib.parse import urlsplit

import dj_database_url
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def env_bool(name, default):
    value = os.getenv(name)
    if value is None or value.strip() == "":
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def env_list(name):
    return [item.strip() for item in os.getenv(name, "").split(",") if item.strip()]


# ---------------------------------------------------------------------------
# Core
# ---------------------------------------------------------------------------

SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    raise ImproperlyConfigured("SECRET_KEY must be configured in the environment.")

# Render sets RENDER=true in every service environment.
ON_RENDER = bool(os.getenv("RENDER"))

# Debug mode: on locally, off on Render unless DJANGO_DEBUG says otherwise.
DEBUG = env_bool("DJANGO_DEBUG", default=not ON_RENDER)

# The one public address of the site. Canonical links, Open Graph tags,
# structured data and the host redirect all derive from it.
SITE_URL = os.getenv("SITE_URL", "https://yemantechnology.com").rstrip("/")
CANONICAL_HOST = urlsplit(SITE_URL).hostname or ""

ALLOWED_HOSTS = env_list("ALLOWED_HOSTS")

RENDER_EXTERNAL_HOSTNAME = os.getenv("RENDER_EXTERNAL_HOSTNAME")
if RENDER_EXTERNAL_HOSTNAME and RENDER_EXTERNAL_HOSTNAME not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)

if CANONICAL_HOST:
    for host in (CANONICAL_HOST, f"www.{CANONICAL_HOST}"):
        if host not in ALLOWED_HOSTS:
            ALLOWED_HOSTS.append(host)

if DEBUG:
    for host in ("localhost", "127.0.0.1", "[::1]"):
        if host not in ALLOWED_HOSTS:
            ALLOWED_HOSTS.append(host)


# ---------------------------------------------------------------------------
# Applications and middleware
# ---------------------------------------------------------------------------

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.sitemaps",
    "website",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "website.middleware.CanonicalHostRedirectMiddleware",
    "website.middleware.SecurityHeadersMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "website.middleware.AdminLoginThrottleMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "website.context_processors.site",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"


# ---------------------------------------------------------------------------
# Database and cache
# ---------------------------------------------------------------------------

DATABASE_URL = os.getenv("DATABASE_URL")

if DATABASE_URL:
    DATABASES = {
        "default": dj_database_url.parse(
            DATABASE_URL,
            conn_max_age=600,
            conn_health_checks=True,
        )
    }
elif DEBUG:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }
else:
    raise ImproperlyConfigured("DATABASE_URL must be configured in production.")

# The cache only backs rate limiting. In-process memory is enough for a
# single Render instance; switch to Redis before scaling to several.
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "yeman-website",
    }
}


# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 12}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# The admin lives at a configurable path so automated scanners that probe
# /admin/ find nothing. Example: ADMIN_URL_PATH=manage-7f3k2/
ADMIN_URL_PATH = os.getenv("ADMIN_URL_PATH", "admin/").strip("/") + "/"

# Sign-in attempts per client IP before the admin login answers 429.
ADMIN_LOGIN_MAX_ATTEMPTS = int(os.getenv("ADMIN_LOGIN_MAX_ATTEMPTS", "10"))
ADMIN_LOGIN_WINDOW_SECONDS = int(os.getenv("ADMIN_LOGIN_WINDOW_SECONDS", "900"))


# ---------------------------------------------------------------------------
# Internationalisation
# ---------------------------------------------------------------------------

LANGUAGE_CODE = "en"
TIME_ZONE = os.getenv("TIME_ZONE", "Africa/Addis_Ababa")
USE_I18N = True
USE_TZ = True


# ---------------------------------------------------------------------------
# Static files
# ---------------------------------------------------------------------------

STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

if not DEBUG:
    STORAGES = {
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
    }

# Non-hashed copies (e.g. the web manifest's icon paths) are cached for a day.
WHITENOISE_MAX_AGE = 60 * 60 * 24


# ---------------------------------------------------------------------------
# Security
# ---------------------------------------------------------------------------

CSRF_TRUSTED_ORIGINS = env_list("CSRF_TRUSTED_ORIGINS")
for origin in (SITE_URL, f"https://www.{CANONICAL_HOST}" if CANONICAL_HOST else ""):
    if origin and origin not in CSRF_TRUSTED_ORIGINS:
        CSRF_TRUSTED_ORIGINS.append(origin)
if RENDER_EXTERNAL_HOSTNAME:
    render_origin = f"https://{RENDER_EXTERNAL_HOSTNAME}"
    if render_origin not in CSRF_TRUSTED_ORIGINS:
        CSRF_TRUSTED_ORIGINS.append(render_origin)

# Render terminates TLS and forwards the original scheme in this header.
if ON_RENDER:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

SECURE_SSL_REDIRECT = env_bool("SECURE_SSL_REDIRECT", default=not DEBUG)
SECURE_REDIRECT_EXEMPT = [r"^healthz/$"]

SECURE_COOKIES = env_bool("SECURE_COOKIES", default=not DEBUG)
SESSION_COOKIE_SECURE = SECURE_COOKIES
CSRF_COOKIE_SECURE = SECURE_COOKIES
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"

SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
X_FRAME_OPTIONS = "DENY"

# HTTP Strict Transport Security. 30 days by default; raise towards a year
# once the apex and www have run on HTTPS without incident.
SECURE_HSTS_SECONDS = int(os.getenv("SECURE_HSTS_SECONDS", "0" if DEBUG else str(60 * 60 * 24 * 30)))
SECURE_HSTS_INCLUDE_SUBDOMAINS = env_bool("SECURE_HSTS_INCLUDE_SUBDOMAINS", False)
SECURE_HSTS_PRELOAD = env_bool("SECURE_HSTS_PRELOAD", False)

# Redirect the *.onrender.com hostname and www to SITE_URL. On by default
# only on Render so local and test runs stay reachable.
CANONICAL_HOST_REDIRECT = env_bool("CANONICAL_HOST_REDIRECT", default=ON_RENDER)
CANONICAL_HOST_EXEMPT_PATHS = ("/healthz/",)

# Optional, cookie-free analytics: https://www.cloudflare.com/web-analytics/
CLOUDFLARE_WEB_ANALYTICS_TOKEN = os.getenv("CLOUDFLARE_WEB_ANALYTICS_TOKEN", "").strip()

# Content Security Policy. The templates contain no inline scripts or
# styles, so the public pages can run a strict policy.
CONTENT_SECURITY_POLICY = {
    "default-src": ["'self'"],
    "script-src": ["'self'", *env_list("CSP_SCRIPT_SRC")],
    "style-src": ["'self'"],
    "img-src": ["'self'", "data:"],
    "font-src": ["'self'"],
    "connect-src": ["'self'", *env_list("CSP_CONNECT_SRC")],
    "frame-ancestors": ["'none'"],
    "form-action": ["'self'"],
    "base-uri": ["'self'"],
    "object-src": ["'none'"],
}
if CLOUDFLARE_WEB_ANALYTICS_TOKEN:
    CONTENT_SECURITY_POLICY["script-src"].append("https://static.cloudflareinsights.com")
    CONTENT_SECURITY_POLICY["connect-src"].append("https://cloudflareinsights.com")
if not DEBUG:
    CONTENT_SECURITY_POLICY["upgrade-insecure-requests"] = []

# Django's admin still relies on a few inline styles.
ADMIN_CONTENT_SECURITY_POLICY = {
    **CONTENT_SECURITY_POLICY,
    "style-src": ["'self'", "'unsafe-inline'"],
}

PERMISSIONS_POLICY = (
    "accelerometer=(), camera=(), geolocation=(), gyroscope=(), "
    "magnetometer=(), microphone=(), payment=(), usb=()"
)


# ---------------------------------------------------------------------------
# Company details shown on the site (all optional except the name)
# ---------------------------------------------------------------------------

COMPANY = {
    "name": "YEMAN",
    "full_name": os.getenv("COMPANY_FULL_NAME", "YEMAN Technology"),
    "tagline": "Software technology company",
    # E.164 for the tel: link, e.g. +251911000000; display is what visitors see.
    "phone": os.getenv("COMPANY_PHONE", "").strip(),
    "phone_display": os.getenv("COMPANY_PHONE_DISPLAY", "").strip() or os.getenv("COMPANY_PHONE", "").strip(),
    # Digits only, with country code, e.g. 251911000000
    "whatsapp": "".join(ch for ch in os.getenv("COMPANY_WHATSAPP", "") if ch.isdigit()),
    # Telegram username without the @
    "telegram": os.getenv("COMPANY_TELEGRAM", "").strip().lstrip("@"),
    "email": os.getenv("COMPANY_EMAIL", "").strip(),
    "address": os.getenv("COMPANY_ADDRESS", "").strip(),
    "city": os.getenv("COMPANY_CITY", "").strip(),
    "country": os.getenv("COMPANY_COUNTRY", "").strip(),
    "hours": os.getenv("COMPANY_HOURS", "").strip(),
    "linkedin": os.getenv("COMPANY_LINKEDIN_URL", "").strip(),
    "facebook": os.getenv("COMPANY_FACEBOOK_URL", "").strip(),
    "instagram": os.getenv("COMPANY_INSTAGRAM_URL", "").strip(),
}
COMPANY["has_direct_contact"] = any(
    COMPANY[key] for key in ("phone", "whatsapp", "telegram", "email")
)
COMPANY["has_social"] = any(COMPANY[key] for key in ("linkedin", "facebook", "instagram"))


# ---------------------------------------------------------------------------
# Contact form and email (Resend HTTPS API)
# ---------------------------------------------------------------------------

CONTACT_FORM_MAX_SUBMISSIONS = int(os.getenv("CONTACT_FORM_MAX_SUBMISSIONS", "5"))
CONTACT_FORM_WINDOW_SECONDS = int(os.getenv("CONTACT_FORM_WINDOW_SECONDS", "900"))

RESEND_API_KEY = os.getenv("RESEND_API_KEY", "")
RESEND_FROM_EMAIL = os.getenv("RESEND_FROM_EMAIL", "")
CONTACT_NOTIFICATION_EMAIL = os.getenv("CONTACT_NOTIFICATION_EMAIL", "")


# ---------------------------------------------------------------------------
# Misc
# ---------------------------------------------------------------------------

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "simple": {"format": "{levelname} {asctime} {name}: {message}", "style": "{"},
    },
    "handlers": {
        "console": {"class": "logging.StreamHandler", "formatter": "simple"},
    },
    "root": {"handlers": ["console"], "level": "WARNING"},
    "loggers": {
        "website": {"handlers": ["console"], "level": "INFO", "propagate": False},
        "django.request": {"handlers": ["console"], "level": "WARNING", "propagate": False},
    },
}
