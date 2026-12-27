# Demo brand

The recordings and screenshots on the website show a fictional company,
Demo Steam Works PLC, so that no invented figure is shown under the client's
name or logo. Before recording, copy these two templates over
`core/templates/core/_brand.html` and `core/templates/core/_logo.html` in the
throwaway export of steam-erp (never in the real repository), and run
`scripts/tours/rename_fictional.py` against the demo database, which sets the
company profile's name and gives the data invented customer names.
