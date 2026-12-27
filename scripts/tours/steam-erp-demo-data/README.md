# Demo data behind the Steam ERP recording

The Steam ERP clip was recorded from a throwaway copy of steam-erp filled with
fictional data: its own `manage.py load_demo_data`, then these scripts, run in
the steam-erp checkout against that throwaway database only, in this order:

    manage.py shell < enrich.py        # names, customers, projects, payments, stock, tasks, payroll...
    manage.py shell < production.py    # products, production runs and product sales
    manage.py shell < scale.py         # a year of history: 86 projects, purchases, issues, labour, sales
    manage.py shell < ../rename_fictional.py   # the fictional company name and invented customer names

They expect a superuser named `demo-owner`. Never run them against the live
database. They belong in steam-erp as a proper command eventually; they are
kept here so the recording can be reproduced in the meantime.
