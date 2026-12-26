# YEMAN website

The public website of YEMAN, a software technology company:
<https://yemantechnology.com>.

A small Django application: a one-page marketing site, one case-study page,
a contact form that stores enquiries and emails them through Resend, and the
Django admin for reading enquiries.

## Stack

- Python 3.12+, Django 5.2, gunicorn
- WhiteNoise for static files (hashed, compressed, long-cached)
- PostgreSQL on Render (`DATABASE_URL`), SQLite locally
- Resend HTTPS API for transactional email (no SMTP)

## Local development

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # then set SECRET_KEY
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Run the tests with `python manage.py test`.

To preview production behaviour (hashed static files, branded error pages,
security headers) run with `DJANGO_DEBUG=False`, `ALLOWED_HOSTS=localhost,127.0.0.1`
and `SECURE_SSL_REDIRECT=False`, after `python manage.py collectstatic`.

## Configuration

Every setting comes from environment variables; `.env.example` documents all
of them. The ones worth knowing:

| Variable | Purpose |
| --- | --- |
| `SITE_URL` | The canonical address. `www.` and `*.onrender.com` redirect to it. |
| `ADMIN_URL_PATH` | Private admin path (default `admin/`). |
| `COMPANY_*` | Phone, WhatsApp, Telegram, email, address, socials. Only set values are shown. |
| `RESEND_*`, `CONTACT_NOTIFICATION_EMAIL` | Contact-form email delivery. |
| `CLOUDFLARE_WEB_ANALYTICS_TOKEN` | Optional cookie-free analytics. |

## Deployment (Render)

`build.sh` installs dependencies, collects static files and runs migrations.
Point the service's health check at `/healthz/`; that path is exempt from the
HTTPS and canonical-host redirects.

The service is a free instance, which sleeps after fifteen idle minutes. The
workflow `.github/workflows/keep-awake.yml` requests `/healthz/` every ten
minutes from 06:00 to midnight Addis Ababa time, so daytime visitors do not
wait for a cold start. The hours are a trade-off against the workspace's 750
free instance hours a month, which the other free service shares.

## Brand assets

Favicons, the web-app icons and the social preview image are generated from
`static/images/yeman-symbol.png` and `static/images/yeman-logo-english-white.png`
by `scripts/generate_brand_assets.py` (needs Pillow, development only).
Portfolio screenshots are converted to WebP by `scripts/optimize_images.py`.

## Case studies

The portfolio is a registry of `CaseStudy` entries in `website/portfolio.py`.
Each entry drives its own page at `/portfolio/<slug>/`, its card in the Work
section of the home page, the footer links and the sitemap, so adding a project
means adding one entry and its screenshots. Put the source PNGs in
`static/images/portfolio-src/` (not committed) with the entry's image stems,
then run `scripts/optimize_images.py` to write the responsive WebP files to
`static/images/portfolio/`, which are committed.
