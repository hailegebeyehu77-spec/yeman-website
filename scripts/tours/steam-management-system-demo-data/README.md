# Demo data behind the Steam Management System recording

The older system's clip was recorded from a throwaway export of the
Steam_Management_System repository with its default SQLite database, a
superuser `demo-owner` with the OWNER role, and these scripts, in this order:

    manage.py shell < seed.py          # customers, projects, payments, workers, stock, purchases
    manage.py shell < scale.py         # a year and a half of history: 68 projects, purchases, issues
    manage.py shell < ../rename_fictional.py   # invented names for customers that could be read as real businesses

Everything they create is fictional. Never run them against a real database.
