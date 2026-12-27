"""Give a demo database clearly invented names before recording or screenshots.

Run in Django's shell inside the throwaway copy of steam-erp or of the Steam
Management System, against the demo database only, never a live one:

    DATABASE_URL=sqlite:///.../demo.sqlite3 python manage.py shell < scripts/tours/rename_fictional.py

The company profile (steam-erp) is set to DEMO_COMPANY_NAME, by default
ADDIS IMPORT PLC as the live system shows it (the owner's decision of
2026-12-27), with blank tax numbers and contact details; set it to a made-up
name such as "Demo Steam Works PLC" for a demo that must not show the client.
Customer and supplier names that could be read as real businesses are replaced
with invented ones, and any text that quoted an old name (project titles,
notes, descriptions) is updated to match. People's names in the demo data are
ordinary invented names and are left alone.
"""

import os

from django.apps import apps
from django.db import transaction

COMPANY = {
    "name": os.environ.get("DEMO_COMPANY_NAME", "ADDIS IMPORT PLC"),
    "tin": "",
    "vat_number": "",
    "phone": "",
    "email": "",
    "address": "Addis Ababa",
}

CUSTOMERS = {
    "Harmony Hotel Bole": "Bole Skyline Hotel",
    "Bole Grand Hotel": "Bole Garden Court Hotel",
    "Mexico Square Hotel": "Lideta Crossing Hotel",
    "Mekelle Grand Hotel": "Mekelle Northern Star Hotel",
    "Dire Dawa Palace Hotel": "Dire Dawa Oasis Hotel",
    "Wolaita Sodo Grand Hotel": "Wolaita Sodo Highland Hotel",
    "Jimma Sunrise Hotel": "Jimma Coffee Garden Hotel",
    "Adama Sunshine Resort": "Adama Hot Springs Resort",
    "Zemen Tower Offices": "Sarbet Tower Offices",
    "Bahir Dar Blue Nile Spa": "Bahir Dar Riverside Spa",
    "Ambo Mineral Springs Hotel": "Ambo Highland Guest House",
    "Gondar Fasil Lodge": "Gondar Hilltop Lodge",
    "Harar Jugol Boutique Hotel": "Harar Old Town Guest House",
    "Arba Minch Paradise Lodge": "Arba Minch Twin Lakes Lodge",
    "Lakeview Resort Hawassa": "Hawassa Sunset Resort",
    "Lake Langano Eco Lodge": "Lake Langano Sands Lodge",
    "Grace Private Clinic": "Gerji Family Clinic",
    "Assosa Green Hotel": "Assosa Bamboo Hotel",
    "Blue Nile Hotel": "Riverside Garden Hotel",
    "Green Hills Resort": "Entoto Hills Resort",
}

SUPPLIERS = {
    "Addis Glass & Aluminium": "Kality Glass & Aluminium Works",
    "Addis Timber Trading": "Kality Timber Trading",
    "Habesha Building Supplies": "Highland Building Supplies",
    "Nile Sanitary Imports": "Lakeside Sanitary Imports",
}


def text_fields(model):
    return [f.name for f in model._meta.fields if f.get_internal_type() in ("CharField", "TextField")]


renamed = {}
with transaction.atomic():
    if apps.is_installed("core"):
        try:
            from core.models import CompanyProfile
        except ImportError:
            CompanyProfile = None
        if CompanyProfile is not None and hasattr(CompanyProfile, "get"):
            profile = CompanyProfile.get()
            for field, value in COMPANY.items():
                if hasattr(profile, field):
                    setattr(profile, field, value)
            profile.save()
            print("company:", profile.name)

    Customer = apps.get_model("customers", "Customer")
    for customer in Customer.objects.all():
        new = CUSTOMERS.get(customer.name)
        if new:
            renamed[customer.name] = new
            Customer.objects.filter(pk=customer.pk).update(name=new)

    Supplier = apps.get_model("projects", "Supplier")
    for supplier in Supplier.objects.all():
        new = SUPPLIERS.get(supplier.company_name)
        if new:
            renamed[supplier.company_name] = new
            Supplier.objects.filter(pk=supplier.pk).update(company_name=new)

    # Text that quoted an old name, updated without running model save() logic.
    touched = {}
    if renamed:
        for model in apps.get_models():
            fields = text_fields(model)
            if not fields or model in (Customer, Supplier) or model._meta.app_label in ("sessions", "admin", "auth", "accounts", "contenttypes"):
                continue
            for obj in model.objects.all():
                changes = {}
                for field in fields:
                    value = getattr(obj, field)
                    if not isinstance(value, str) or not value:
                        continue
                    new_value = value
                    for old, new in renamed.items():
                        if old in new_value:
                            new_value = new_value.replace(old, new)
                    if new_value != value:
                        changes[field] = new_value
                if changes:
                    model.objects.filter(pk=obj.pk).update(**changes)
                    touched[model._meta.label] = touched.get(model._meta.label, 0) + 1

print("renamed:", len(renamed), "names |", "other rows updated:", touched or "none")
leftovers = [n for n in Customer.objects.values_list("name", flat=True) if n in CUSTOMERS] + \
            [n for n in Supplier.objects.values_list("company_name", flat=True) if n in SUPPLIERS]
print("old names left:", leftovers or "none")
