YEMAN HOMEPAGE REDESIGN — V3

WHAT IS INCLUDED
- website/templates/website/base.html
- website/templates/website/home.html
- static/css/style.css
- static/images/yeman-symbol.png
- static/images/yeman-hero-tech.webp
- static/images/yeman-workspace.webp

DESIGN IMPROVEMENTS
- Stronger header and brand lockup using the supplied YEMAN emblem.
- More balanced hero layout with an abstract technology illustration.
- About section with a supporting workspace photograph and concise copy.
- Consistent service cards with custom inline SVG icons.
- Clear four-stage project process section.
- More prominent Steam Management System portfolio card.
- Cleaner contact form presentation and footer hierarchy.
- Responsive layouts for desktop, tablet, and mobile screens.
- Focus states, skip link, and reduced-motion support.

DJANGO / FUNCTIONALITY PRESERVED
- Uses the existing website:home URL.
- Uses the existing website:steam_project URL.
- Retains contact form fields: website, name, email, subject, message.
- Retains the CSRF token, honeypot field, validation errors, and Django messages.
- Retains the existing static/js/main.js script reference.
- Keeps legacy CSS variables and project-detail/gallery styles for the existing Steam project detail page.

NOT INCLUDED / NOT OVERWRITTEN
- .env, SECRET_KEY, email credentials, database, views.py, forms.py, models.py,
  admin.py, urls.py, or static/js/main.js.
- The existing portfolio screenshot is not bundled. The homepage expects:
  static/images/portfolio/steam-dashboard.png
  Keep your existing privacy-reviewed image in that location.

INSTALLATION
1. Stop runserver using Control+C.
2. Back up the current files before extracting the archive. Example commands
   from the project root:

   mkdir -p ~/Desktop/yeman-backup-before-v3
   cp website/templates/website/base.html ~/Desktop/yeman-backup-before-v3/
   cp website/templates/website/home.html ~/Desktop/yeman-backup-before-v3/
   cp static/css/style.css ~/Desktop/yeman-backup-before-v3/
   cp static/images/yeman-symbol.png ~/Desktop/yeman-backup-before-v3/ 2>/dev/null || true
   cp static/images/yeman-hero-tech.webp ~/Desktop/yeman-backup-before-v3/ 2>/dev/null || true

3. Extract this ZIP into the yeman-website project root, allowing files to be
   overwritten. The new workspace image will be added under static/images/.

4. Run:
   python manage.py check
   python manage.py findstatic css/style.css --verbosity 2
   python manage.py findstatic images/yeman-symbol.png
   python manage.py findstatic images/yeman-hero-tech.webp
   python manage.py findstatic images/yeman-workspace.webp
   python manage.py findstatic images/portfolio/steam-dashboard.png

5. Start the development server:
   python manage.py runserver 8001

6. Open http://127.0.0.1:8001/ and hard-refresh with Command+Shift+R.
   Check desktop and mobile navigation, all section links, the Steam project
   details page, and submit a test contact message to confirm email behavior.

IMPORTANT
- If findstatic reports a different style.css path earlier in Django's static
  search order, check for a duplicate stylesheet in another app static folder.
- Review the Steam dashboard screenshot for personal or confidential client
  information before publishing the website.
- This archive is a front-end template/static update; it does not change the
  Django backend or deployment configuration.

አማርኛ ማስታወሻ
- ZIP ፋይሉን ከመጫንህ በፊት የአሁኑን ፋይሎች backup አድርግ።
- ZIP ፋይሉን በ yeman-website ዋና ፎልደር ውስጥ extract አድርግ።
- .env እና backend ፋይሎችህ አይቀየሩም።
- python manage.py check አስኪድ፣ ከዚያ runserver አስጀምር።
- Contact Form እና Steam project page መስራታቸውን አረጋግጥ።
