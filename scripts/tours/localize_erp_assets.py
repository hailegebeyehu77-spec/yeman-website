"""Make a throwaway export of steam-erp load its page assets from disk.

steam-erp's pages take Bootstrap, the Bootstrap icon font, the Inter and Noto
Sans Ethiopic fonts, Turbo and Chart.js from the jsDelivr CDN (the print
templates also ask Google Fonts). On a slow or patchy connection the first
load of every page waits on them, pages render half-styled and the recorder's
steps time out. Run this once against the throwaway export before recording:

    .venv/bin/python scripts/tours/localize_erp_assets.py /path/to/throwaway/steam-erp

It copies the files into core/static/core/vendor/ (and the font files each
stylesheet refers to) and rewrites the four templates that load them to use
{% static %} instead. It changes the export only; never run it in the real
repository.
"""

import pathlib
import re
import sys
import time
import urllib.request

CDN = "https://cdn.jsdelivr.net/npm/"
GOOGLE_FONTS = "https://fonts.googleapis.com/css2?family=Noto+Sans+Ethiopic:wght@400;700&display=swap"
VENDOR = "core/vendor/"

# CDN path -> file under core/static/core/vendor/
ASSETS = {
    "bootstrap@5.3.7/dist/css/bootstrap.min.css": "bootstrap/bootstrap.min.css",
    "bootstrap@5.3.7/dist/js/bootstrap.bundle.min.js": "bootstrap/bootstrap.bundle.min.js",
    "bootstrap-icons@1.13.1/font/bootstrap-icons.css": "bootstrap-icons/font/bootstrap-icons.css",
    "@fontsource-variable/inter@5/index.css": "inter/index.css",
    "@fontsource-variable/noto-sans-ethiopic@5/index.css": "noto-sans-ethiopic/index.css",
    "@hotwired/turbo@8.0.23/dist/turbo.es2017-umd.min.js": "turbo/turbo.es2017-umd.min.js",
    "chart.js@4/dist/chart.umd.min.js": "chartjs/chart.umd.min.js",
}

TEMPLATES = [
    "dashboard/templates/dashboard/base.html",
    "accounts/templates/registration/login.html",
    "core/templates/core/print_base.html",
    "core/templates/core/report_print.html",
]


def fetch(url, dest, tries=4):
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0:
        return "kept"
    error = None
    for attempt in range(tries):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "curl/8.7"})
            with urllib.request.urlopen(request, timeout=60) as response:
                data = response.read()
            dest.write_bytes(data)
            return f"{len(data)} bytes"
        except Exception as exc:  # noqa: BLE001 - any network error is retried
            error = exc
            time.sleep(2 * (attempt + 1))
    return f"FAILED ({error})"


def download(static_root):
    queue = [(CDN + src, static_root / dst) for src, dst in ASSETS.items()]
    seen, failed = set(), 0
    while queue:
        url, dest = queue.pop(0)
        if url in seen:
            continue
        seen.add(url)
        result = fetch(url, dest)
        failed += result.startswith("FAILED")
        print(f"{result:>16}  {dest.relative_to(static_root)}", flush=True)
        if dest.suffix == ".css" and dest.exists():
            base = url.rsplit("/", 1)[0] + "/"
            for ref in re.findall(r"""url\(\s*['"]?([^'")?#]+)""", dest.read_text()):
                if ref.startswith(("data:", "http", "//")):
                    continue
                while ref.startswith("./"):
                    ref = ref[2:]
                queue.append((base + ref, dest.parent / ref))
    return failed


def rewrite_templates(root):
    replacements = {CDN + src: VENDOR + dst for src, dst in ASSETS.items()}
    replacements[GOOGLE_FONTS] = VENDOR + ASSETS["@fontsource-variable/noto-sans-ethiopic@5/index.css"]
    for name in TEMPLATES:
        path = root / name
        if not path.exists():
            print(f"{name}: not in this export, skipped")
            continue
        text = original = path.read_text()
        text = re.sub(r'[ \t]*<link rel="preconnect" href="https://[^"]+"[^>]*/>[ \t]*\n', "", text)
        for url, local in replacements.items():
            text = text.replace(f'"{url}"', "\"{% static '" + local + "' %}\"")
        text = re.sub(r'\s+integrity="[^"]+"', "", text)
        text = re.sub(r'\s+crossorigin(="[^"]*")?(?=[\s/>])', "", text)
        if not re.search(r"{%\s*load\b[^%]*\bstatic\b", text):
            extends = re.search(r"{%\s*extends\b[^%]*%}[ \t]*\n?", text)
            at = extends.end() if extends else 0
            text = text[:at] + "{% load static %}\n" + text[at:]
        path.write_text(text)
        left = re.findall(r'(?:href|src)="https?://[^"]+"', text)
        print(f"{name}: {'rewritten' if text != original else 'already local'}; external links left: {left or 'none'}")


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    root = pathlib.Path(sys.argv[1]).resolve()
    if not (root / "manage.py").exists() or not (root / "core" / "static" / "core").is_dir():
        sys.exit(f"{root} does not look like a steam-erp checkout")
    failed = download(root / "core" / "static" / "core" / "vendor")
    rewrite_templates(root)
    if failed:
        sys.exit(f"{failed} file(s) could not be fetched; run the script again")


if __name__ == "__main__":
    main()
