# Fictional demo brand (optional)

The website's recordings and screenshots show the client's own logo and name,
ADDIS IMPORT PLC, with sample figures and a "Demo data · sample figures" badge
(the owner's decision of 2026-12-27). These two templates are kept for a demo
that must not show the client at all: copy them over
`core/templates/core/_brand.html` and `core/templates/core/_logo.html` in the
throwaway export of steam-erp (never in the real repository), and run
`scripts/tours/rename_fictional.py` with `DEMO_COMPANY_NAME="Demo Steam Works
PLC"` against the demo database so the company profile matches the logo.
