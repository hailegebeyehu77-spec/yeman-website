"""Bigger fictional history for the throwaway Steam ERP demo database (video only).

Run after load_demo_data, enrich.py and production.py:  manage.py shell < scale.py
Adds customers, projects with stage payments, purchases received into stock,
approved material issues, labour, expenses, production runs and product sales,
so the dashboards show an established, busy business. Never run it against a
live database.
"""
import random
from datetime import date, datetime, time, timedelta
from decimal import ROUND_UP, Decimal as D

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Count, Sum
from django.utils import timezone

from core.models import Branch
from core.numbering import next_number
from customers.models import Customer
from finance.models import MoneyAccount
from finance.postings import post_labor_cost, post_material_issue, post_project_expense
from inventory.models import Warehouse
from inventory.services import change_level, quantity_in
from manufacturing import services as ms
from manufacturing.models import Product, ProductionRun, ProductSale, ProductSaleLine, ProductSalePayment
from manufacturing.services import (confirm_production, new_run_number, new_sale_number, record_product_sale,
                                    record_sale_payment, refill_from_recipe)
from projects.models import (LaborCost, Material, MaterialIssue, MaterialIssueItem, Payment, Project, ProjectExpense,
                             Purchase, PurchaseItem, StockTransaction, Supplier, Worker)
from purchasing.services import receive_goods
from sales.services import record_customer_payment

rng = random.Random(2026)
owner = get_user_model().objects.get(username="demo-owner")
today = timezone.localdate()
day = lambda n: today + timedelta(days=n)
tz = timezone.get_current_timezone()
at = lambda d, h=9, m=30: timezone.make_aware(datetime.combine(d, time(h, m)), tz)
money = lambda x: D(x).quantize(D("0.01"))


def step(name, fn):
    try:
        fn()
        print("ok  ", name)
    except Exception as error:
        import traceback
        traceback.print_exc()
        print("FAIL", name, "->", repr(error)[:300])


def month_start(months_ago):
    y, m = today.year, today.month - months_ago
    while m <= 0:
        y -= 1
        m += 12
    return date(y, m, 1)


def month_day(months_ago):
    start = month_start(months_ago)
    if months_ago == 0:
        return start + timedelta(days=rng.randint(0, max(0, today.day - 3)))
    return start + timedelta(days=rng.randint(0, 27))


addis = Branch.objects.get(name__startswith="Addis")
hawassa = Branch.objects.get(name__startswith="Hawassa")
main = Warehouse.objects.get(is_main=True)
factory = Warehouse.objects.get(name__startswith="Factory")
field_workers = list(Worker.objects.exclude(specialty="PRODUCTION").order_by("id")) or list(Worker.objects.order_by("id"))
production_worker = Worker.objects.filter(specialty="PRODUCTION").first() or field_workers[-1]
cash = MoneyAccount.objects.filter(kind="CASH").first()
bank = MoneyAccount.objects.filter(kind="BANK").first()

# --- suppliers and the material catalogue -------------------------------------------------
NEW_SUPPLIERS = {"Merkato Tiles Depot": ("Meseret Alemu", "0911000306", "Merkato, Addis Ababa"),
                 "Addis Glass & Aluminium": ("Fikru Tesfaye", "0911000307", "Kality, Addis Ababa")}
suppliers = {}


def make_suppliers():
    names = {f.name for f in Supplier._meta.get_fields()}
    for name, (contact, phone, address) in NEW_SUPPLIERS.items():
        defaults = {k: v for k, v in (("contact_person", contact), ("phone", phone), ("address", address)) if k in names}
        Supplier.objects.get_or_create(company_name=name, defaults=defaults)
    for s in Supplier.objects.all():
        suppliers[s.company_name] = s
step("suppliers", make_suppliers)

# name, unit, price, supplier, target stock in the main store, minimum stock
CATALOGUE = [
    ("Pine board", "M2", 900, "Timber Supplier", 160, 40),
    ("Ceramic tile", "M2", 1200, "Merkato Tiles Depot", 2400, 300),
    ("Marble floor tile", "M2", 1800, "Merkato Tiles Depot", 520, 120),
    ("Finnish spruce panel", "PANEL", 1250, "Timber Supplier", 380, 80),
    ("Cedar bench boards", "PIECE", 350, "Timber Supplier", 650, 150),
    ("Aspen bench boards", "PIECE", 420, "Timber Supplier", 400, 100),
    ("Insulation foil roll", "ROLL", 1900, "Timber Supplier", 45, 10),
    ("Mineral wool batt", "PACK", 640, "Timber Supplier", 160, 40),
    ("Sauna door handle set", "SET", 1450, "Timber Supplier", 25, 6),
    ("Steam generator 6 kW", "PIECE", 60000, "Heater Supplier", 5, 2),
    ("Steam generator 9 kW", "PIECE", 78000, "Heater Supplier", 4, 2),
    ("Steam generator 12 kW", "PIECE", 95000, "Heater Supplier", 2, 3),
    ("Sauna heater 9 kW", "PIECE", 45000, "Heater Supplier", 5, 2),
    ("Sauna heater 6 kW", "PIECE", 36500, "Heater Supplier", 6, 2),
    ("Sauna heater 12 kW", "PIECE", 58000, "Heater Supplier", 2, 3),
    ("Thermostat controller", "PIECE", 6500, "Heater Supplier", 12, 4),
    ("Digital control panel", "PIECE", 12500, "Heater Supplier", 9, 3),
    ("LED sauna light", "PIECE", 2200, "Heater Supplier", 40, 10),
    ("Chromotherapy LED kit", "SET", 6500, "Heater Supplier", 10, 3),
    ("Aromatherapy dispenser", "PIECE", 9800, "Heater Supplier", 8, 3),
    ("Steam nozzle set", "SET", 2800, "Heater Supplier", 14, 4),
    ("Ventilation grille", "PIECE", 850, "Heater Supplier", 40, 10),
    ("Copper pipe 15 mm", "METER", 380, "Heater Supplier", 400, 100),
    ("Glass door", "PIECE", 18000, "Addis Glass & Aluminium", 7, 3),
    ("Tempered glass door 8 mm", "PIECE", 14500, "Addis Glass & Aluminium", 14, 4),
    ("Shower tray 90x90", "PIECE", 6200, "Addis Glass & Aluminium", 9, 3),
    ("Shower mixer set", "SET", 4800, "Addis Glass & Aluminium", 12, 4),
    ("Rain shower head", "PIECE", 3900, "Addis Glass & Aluminium", 15, 4),
    ("Stainless hinges", "PAIR", 320, "Addis Glass & Aluminium", 120, 30),
    ("Screws, box of 500", "BOX", 180, "Addis Glass & Aluminium", 90, 20),
    ("PVC drain pipe 3 m", "PIECE", 210, "Addis Glass & Aluminium", 300, 60),
    ("Waterproof membrane", "ROLL", 3200, "Chemical Supplier", 60, 15),
    ("Tile adhesive 25 kg", "BAG", 480, "Chemical Supplier", 320, 80),
    ("Grout 5 kg", "BAG", 260, "Chemical Supplier", 180, 40),
    ("Epoxy sealant", "TUBE", 950, "Chemical Supplier", 70, 20),
    ("Resin", "KG", 400, "Chemical Supplier", 900, 200),
    ("Fiberglass mat", "KG", 300, "Chemical Supplier", 350, 80),
    ("Gelcoat", "KG", 650, "Chemical Supplier", 180, 40),
    ("Hardener", "LITER", 900, "Chemical Supplier", 60, 80),
    ("Mould release wax", "CAN", 1200, "Chemical Supplier", 0, 6),
    ("Pigment paste", "CAN", 1650, "Chemical Supplier", 30, 8),
    ("Fibreglass sheet 2 m", "SHEET", 2400, "Chemical Supplier", 60, 15),
]
materials, prices, supplier_of = {}, {}, {}


def make_materials():
    for name, unit, price, sup, target, minimum in CATALOGUE:
        material, created = Material.objects.get_or_create(name=name, defaults=dict(
            unit=unit, current_stock=D(0), minimum_stock=D(minimum), purchase_price=D(price),
            supplier=suppliers[sup], reorder_quantity=D(minimum * 2)))
        if not created:
            material.minimum_stock = D(minimum)
            material.reorder_quantity = D(minimum * 2)
            material.save(update_fields=["minimum_stock", "reorder_quantity"])
        materials[name], prices[name], supplier_of[name] = material, price, sup
step("materials", make_materials)

# --- customers ---------------------------------------------------------------------------
SOUTH = {"Hawassa", "Shashemene", "Arba Minch", "Dilla", "Wolaita Sodo", "Langano", "Hosaena", "Ziway", "Arsi Negele"}
KIND_FACTOR = {"HOTEL": 1.7, "RESORT": 1.9, "CLUB": 1.4, "SPA": 1.5, "HOME": 1.0, "OFFICE": 1.2, "HOSPITAL": 1.6, "LODGE": 1.5}
CUSTOMERS = [
    ("Harmony Hotel Bole", "HOTEL", "Addis Ababa", "Bole"), ("Lake Langano Eco Lodge", "LODGE", "Langano", "Langano"),
    ("Sheger Wellness Spa", "SPA", "Addis Ababa", "Kazanchis"), ("Bole Medhanialem Fitness", "CLUB", "Addis Ababa", "Bole"),
    ("Tsegaye Family Residence", "HOME", "Addis Ababa", "CMC"), ("Zemen Tower Offices", "OFFICE", "Addis Ababa", "Kazanchis"),
    ("Grace Private Clinic", "HOSPITAL", "Addis Ababa", "Gerji"), ("Dire Dawa Palace Hotel", "HOTEL", "Dire Dawa", "Kezira"),
    ("Gondar Fasil Lodge", "LODGE", "Gondar", "Piazza"), ("Jimma Sunrise Hotel", "HOTEL", "Jimma", "Merkato"),
    ("Adama Sunshine Resort", "RESORT", "Adama", "Boku"), ("Bahir Dar Blue Nile Spa", "SPA", "Bahir Dar", "Kebele 11"),
    ("Mekonnen Residence", "HOME", "Addis Ababa", "Ayat"), ("Yared Residence", "HOME", "Addis Ababa", "Summit"),
    ("Hiwot Residence", "HOME", "Addis Ababa", "Lebu"), ("Abay Sports Club", "CLUB", "Addis Ababa", "Megenagna"),
    ("Arba Minch Paradise Lodge", "LODGE", "Arba Minch", "Secha"), ("Shashemene Rift Hotel", "HOTEL", "Shashemene", "Centre"),
    ("Dilla Coffee Lodge", "LODGE", "Dilla", "Centre"), ("Wolaita Sodo Grand Hotel", "HOTEL", "Wolaita Sodo", "Centre"),
    ("Hawassa Lakeside Villa", "HOME", "Hawassa", "Tabor"), ("Tabor Hill Guest House", "HOTEL", "Hawassa", "Tabor"),
    ("Bishoftu Crater Lake Resort", "RESORT", "Bishoftu", "Babogaya"), ("Debre Zeit Family Spa", "SPA", "Bishoftu", "Centre"),
    ("Ambo Mineral Springs Hotel", "HOTEL", "Ambo", "Centre"), ("Nazret Executive Apartments", "OFFICE", "Adama", "Centre"),
    ("Kality Logistics Staff Club", "CLUB", "Addis Ababa", "Kality"), ("Lideta Health Club", "CLUB", "Addis Ababa", "Lideta"),
    ("Old Airport Residence", "HOME", "Addis Ababa", "Old Airport"), ("Sarbet Garden Home", "HOME", "Addis Ababa", "Sarbet"),
    ("Bole Rwanda Villa", "HOME", "Addis Ababa", "Bole Rwanda"), ("Addis Hilltop Apartments", "HOME", "Addis Ababa", "Yeka"),
    ("Entoto Eco Spa", "SPA", "Addis Ababa", "Entoto"), ("Meskel Flower Hotel", "HOTEL", "Addis Ababa", "Meskel Flower"),
    ("Piassa Heritage Hotel", "HOTEL", "Addis Ababa", "Piassa"), ("Megenagna Business Hotel", "HOTEL", "Addis Ababa", "Megenagna"),
    ("Kazanchis Diplomat Residence", "HOME", "Addis Ababa", "Kazanchis"), ("Gurd Shola Wellness", "SPA", "Addis Ababa", "Gurd Shola"),
    ("Akaki Steel Staff Clinic", "HOSPITAL", "Addis Ababa", "Akaki"), ("Bole Bulbula Family Home", "HOME", "Addis Ababa", "Bole Bulbula"),
    ("Jemo Towers Gym", "CLUB", "Addis Ababa", "Jemo"), ("Lafto Fitness Hub", "CLUB", "Addis Ababa", "Lafto"),
    ("Mexico Square Hotel", "HOTEL", "Addis Ababa", "Mexico"), ("Sululta Highland Lodge", "LODGE", "Sululta", "Centre"),
    ("Holeta Rose Farm Guest House", "HOTEL", "Holeta", "Centre"), ("Debre Birhan Mountain Resort", "RESORT", "Debre Birhan", "Centre"),
    ("Harar Jugol Boutique Hotel", "HOTEL", "Harar", "Jugol"), ("Semera Desert Lodge", "LODGE", "Semera", "Centre"),
    ("Assosa Green Hotel", "HOTEL", "Assosa", "Centre"), ("Gambella River Lodge", "LODGE", "Gambella", "Centre"),
    ("Bonga Forest Lodge", "LODGE", "Bonga", "Centre"), ("Hosaena Central Hotel", "HOTEL", "Hosaena", "Centre"),
    ("Butajira Family Residence", "HOME", "Butajira", "Centre"), ("Ziway Lakeshore Resort", "RESORT", "Ziway", "Lakeshore"),
    ("Negele Arsi Hot Springs", "SPA", "Arsi Negele", "Centre"), ("Unity Park View Apartments", "HOME", "Addis Ababa", "Arat Kilo"),
]
customers = {}


def make_customers():
    for i, (name, kind, city, area) in enumerate(CUSTOMERS):
        address = f"{area}, {city}" if area != city and area != "Centre" else city
        customers[name], _ = Customer.objects.get_or_create(phone=f"09110003{i:02d}", defaults={"name": name, "address": address})
step("customers", make_customers)

# --- projects and stage payments ----------------------------------------------------------
HISTORY = {14: 2, 13: 2, 12: 3, 11: 3, 10: 4, 9: 4, 8: 4, 7: 5, 6: 5, 5: 6, 4: 6, 3: 7, 2: 7, 1: 7, 0: 5}
TYPE_W = [("STEAM", 38), ("SAUNA", 30), ("MOROCCO", 14), ("WOOD", 10), ("SHOWER", 8)]
TYPE_RANGE = {"STEAM": (320000, 780000), "SAUNA": (260000, 650000), "MOROCCO": (280000, 620000), "WOOD": (140000, 380000), "SHOWER": (75000, 190000)}
TYPICAL = {"STEAM": 520000, "SAUNA": 450000, "MOROCCO": 430000, "WOOD": 250000, "SHOWER": 130000}
FINISH = {"STEAM": ["CERAMIC", "CERAMIC", "FIBERGLASS"], "SAUNA": ["FINLAND_WOOD", "FINLAND_WOOD", "AUSTRALIAN_WOOD"],
          "MOROCCO": ["CERAMIC"], "WOOD": ["FINLAND_WOOD", "AUSTRALIAN_WOOD"], "SHOWER": ["FIBERGLASS"]}
SHARE = {"DEPOSIT": D("0.50"), "CONSTRUCTION": D("0.45"), "FINAL": D("0.05")}
new_projects = []


def status_for(age):
    if age >= 95:
        return "COMPLETED"
    if age >= 65:
        return "INSTALLATION" if rng.random() < 0.7 else "COMPLETED"
    if age >= 35:
        return "CONSTRUCTION"
    if age >= 14:
        return "MATERIAL" if rng.random() < 0.7 else "CONSTRUCTION"
    return "DEPOSIT" if rng.random() < 0.6 else "MATERIAL"


def stages_for(status, age):
    if status == "COMPLETED":
        return ("DEPOSIT", "CONSTRUCTION", "FINAL")
    if status == "INSTALLATION" or (status == "CONSTRUCTION" and age >= 45):
        return ("DEPOSIT", "CONSTRUCTION")
    return ("DEPOSIT",)


def pay(project, stages):
    for stage in stages:
        if stage == "DEPOSIT":
            when = project.order_date + timedelta(days=rng.randint(0, 3))
        elif stage == "CONSTRUCTION":
            when = project.order_date + timedelta(days=rng.randint(28, 42))
        else:
            when = project.delivery_date + timedelta(days=rng.randint(0, 6))
        when = max(project.order_date, min(when, today))
        amount = (project.total_price * SHARE[stage]).quantize(D("0.01"))
        method = rng.choices(["BANK", "CASH", "MOBILE"], weights=[6, 3, 2])[0]
        record_customer_payment(Payment(project=project, amount=amount, payment_date=when, stage=stage, method=method), user=owner)


def make_projects():
    dates = sorted(month_day(m) for m, n in HISTORY.items() for _ in range(n))
    specs = list(zip([f"PRJ-S{n:03d}" for n in range(24, 94)], dates))
    specs += list(zip([f"PRJ-S{n:03d}" for n in range(104, 110)], [day(0), day(-1), day(-3), day(-5), day(-8), day(-11)]))
    for index, (number, order_date) in enumerate(specs):
        if Project.objects.filter(project_number=number).exists():
            continue
        name, kind, city, area = rng.choice(CUSTOMERS)
        ptype = rng.choices([t for t, _ in TYPE_W], weights=[w for _, w in TYPE_W])[0]
        lo, hi = TYPE_RANGE[ptype]
        price = int(round(rng.uniform(lo, hi) * KIND_FACTOR[kind] / 5000)) * 5000
        age = (today - order_date).days
        status = "CANCELLED" if index == 7 else status_for(age)
        if status == "COMPLETED":
            delivery = order_date + timedelta(days=rng.randint(55, max(56, min(100, age - 1))))
        else:
            delivery = order_date + timedelta(days=rng.randint(70, 120))
        with transaction.atomic():
            project = Project.objects.create(project_number=number, customer=customers[name], project_type=ptype,
                                             material_type=rng.choice(FINISH[ptype]), status=status, total_price=D(price),
                                             branch=hawassa if city in SOUTH else addis, order_date=order_date, delivery_date=delivery)
            Project.objects.filter(pk=project.pk).update(created_at=at(order_date, rng.randint(8, 17)))
            pay(project, stages_for(status, age))
        new_projects.append(project)
    print("     projects created:", len(new_projects))
step("projects and payments", make_projects)

# --- what each project uses from the store -------------------------------------------------
BOM = {
    "STEAM": [("Ceramic tile", 42), ("Steam generator 6 kW", 1), ("Glass door", 1), ("Waterproof membrane", 3), ("Tile adhesive 25 kg", 14),
              ("Steam nozzle set", 1), ("Digital control panel", 1), ("Copper pipe 15 mm", 18), ("Ventilation grille", 2)],
    "SAUNA": [("Finnish spruce panel", 34), ("Cedar bench boards", 36), ("Sauna heater 9 kW", 1), ("LED sauna light", 3), ("Insulation foil roll", 2),
              ("Mineral wool batt", 8), ("Sauna door handle set", 1), ("Tempered glass door 8 mm", 1)],
    "MOROCCO": [("Marble floor tile", 22), ("Ceramic tile", 30), ("Tile adhesive 25 kg", 16), ("Grout 5 kg", 8), ("Waterproof membrane", 2),
                ("Steam generator 6 kW", 1), ("Epoxy sealant", 3)],
    "WOOD": [("Finnish spruce panel", 24), ("Pine board", 12), ("Screws, box of 500", 2), ("Stainless hinges", 4), ("Epoxy sealant", 2)],
    "SHOWER": [("Shower tray 90x90", 1), ("Shower mixer set", 1), ("Rain shower head", 1), ("Tempered glass door 8 mm", 1), ("PVC drain pipe 3 m", 4),
               ("Epoxy sealant", 2), ("Stainless hinges", 2)],
}
UPGRADE = {("STEAM", "Steam generator 6 kW"): [(1.5, "Steam generator 9 kW"), (2.2, "Steam generator 12 kW")],
           ("SAUNA", "Sauna heater 9 kW"): [(1.6, "Sauna heater 12 kW")]}


def bill_for(project):
    size = float(project.total_price) / TYPICAL[project.project_type]
    rows = []
    for name, base in BOM[project.project_type]:
        for threshold, better in UPGRADE.get((project.project_type, name), []):
            if size >= threshold:
                name = better
        if project.project_type == "SAUNA" and name == "Sauna heater 9 kW" and size < 0.8:
            name = "Sauna heater 6 kW"
        qty = (2 if size >= 1.8 else 1) if base == 1 else max(1, int(round(base * size * rng.uniform(0.85, 1.15))))
        rows.append((name, qty))
    return rows


issue_plan, demand = [], {}


def plan_issues():
    for project in Project.objects.filter(status__in=["CONSTRUCTION", "INSTALLATION", "COMPLETED"]).order_by("order_date"):
        if project.material_issues.filter(status="APPROVED").exists() if hasattr(project, "material_issues") else MaterialIssue.objects.filter(project=project, status="APPROVED").exists():
            continue
        when = max(project.order_date, min(project.order_date + timedelta(days=rng.randint(10, 30)), today))
        rows = bill_for(project)
        for name, qty in rows:
            demand[name] = demand.get(name, 0) + qty
        issue_plan.append((project, rows, when))
    print("     issues planned:", len(issue_plan), "for", sum(v for v in demand.values()), "units")
step("plan material issues", plan_issues)

# --- purchases received into the stores ----------------------------------------------------
purchases_made = []


def make_purchase(supplier, pdate, items, warehouse, receive=True, approve=True, note=""):
    with transaction.atomic():
        po = Purchase.objects.create(
            purchase_number=next_number(Purchase, "PO", field="purchase_number", year=pdate.year), supplier=supplier,
            purchase_date=pdate, expected_delivery_date=pdate + timedelta(days=rng.randint(3, 10)), notes=note,
            approval_status="APPROVED" if approve else "PENDING", approved_by=owner if approve else None,
            approved_at=at(pdate, 11) if approve else None)
        for material, qty, price in items:
            PurchaseItem.objects.create(purchase=po, material=material, quantity=D(qty), unit_price=D(price))
        if receive:
            rdate = min(pdate + timedelta(days=rng.randint(2, 9)), today)
            receive_goods(po, receipt_date=rdate, delivery_note=f"DN-{rng.randint(1000, 9999)}", user=owner, warehouse=warehouse)
    purchases_made.append(po)
    return po


def make_purchases():
    lots = []  # (months ago, supplier name, material name, quantity, warehouse)
    for name, unit, price, sup, target, minimum in CATALOGUE:
        material = materials[name]
        total = D(demand.get(name, 0)) + D(target) - quantity_in(material, None)
        if total <= 0:
            continue
        value = float(total) * price
        k = 1 if total <= 2 else (2 if value < 150000 else (3 if value < 600000 else rng.randint(4, 6)))
        months = sorted(rng.sample(range(0, 15), k), reverse=True)
        if months[0] < 8:
            months[0] = rng.randint(8, 14)
        base = (total / k).quantize(D("1"), rounding=ROUND_UP)
        left = total
        for m in months:
            qty = min(base, left)
            left -= qty
            if qty > 0:
                lots.append((m, sup, name, qty, main))
    for name, qty in (("Resin", 1400), ("Fiberglass mat", 420), ("Gelcoat", 240), ("Hardener", 60), ("Cedar bench boards", 420)):
        for m, share in ((4, 0.5), (1, 0.5)):
            lots.append((m, supplier_of[name], name, D(int(qty * share)), factory))
    groups = {}
    for m, sup, name, qty, warehouse in lots:
        groups.setdefault((m, sup, warehouse.pk), []).append((name, qty, warehouse))
    for (m, sup, _), rows in sorted(groups.items(), key=lambda g: -g[0][0]):
        pdate = month_day(m)
        if m == 0:
            pdate = min(pdate, day(-3))
        items = [(materials[name], qty, int(round(prices[name] * rng.uniform(0.95, 1.06)))) for name, qty, _ in rows]
        make_purchase(suppliers[sup], pdate, items, rows[0][2], note="")
    print("     purchases received:", len(purchases_made))
step("purchases and goods receipts", make_purchases)


def approved_issue(project, rows, when):
    with transaction.atomic():
        issue = MaterialIssue.objects.create(project=project, warehouse=None, issue_date=when, issued_by=owner, status="PENDING",
                                             notes=f"Materials for {project.project_number}")
        items = []
        for name, qty in rows:
            material = Material.objects.get(pk=materials[name].pk)
            available = quantity_in(material, None)
            qty = min(D(qty), available)
            if qty <= 0:
                continue
            items.append(MaterialIssueItem.objects.create(issue=issue, material=material, quantity=qty, unit_cost=material.average_cost))
        if not items:
            issue.delete()
            return None
        for item in items:
            material = Material.objects.get(pk=item.material_id)
            material.current_stock -= item.quantity
            material.save(update_fields=["current_stock"])
            change_level(material, None, -item.quantity)
            StockTransaction.objects.create(material=material, warehouse=None, transaction_type="ISSUE", quantity=item.quantity,
                                            transaction_date=when, project=project, reference=f"Material Issue - {issue.id}",
                                            notes=f"Material issued for {project.project_number}", created_by=owner)
        issue.status, issue.approved_by, issue.approved_at = "APPROVED", owner, at(when, 14)
        issue.save(update_fields=["status", "approved_by", "approved_at"])
        post_material_issue(issue)
    return issue


def make_issues():
    made = sum(1 for project, rows, when in issue_plan if approved_issue(project, rows, when))
    print("     issues approved:", made)
step("material issues", make_issues)

# --- labour and expenses -----------------------------------------------------------------
DESCS = ["Site preparation", "Wall and floor tiling", "Wood panelling", "Heater installation", "Steam generator installation",
         "Plumbing and drainage", "Electrical wiring", "Glass door fitting", "Bench carpentry", "Finishing and handover"]
EXPENSES = [("TRANSPORT", "Transport of materials to site", 3500, 12000), ("FOOD", "Site crew meals", 1200, 4500),
            ("TOOLS", "Blades, bits and consumables", 1800, 9000), ("OTHER", "Site permit and sundries", 1500, 6000)]


def make_costs():
    labour = expenses = 0
    for project in Project.objects.exclude(status__in=["DEPOSIT", "CANCELLED"]).order_by("order_date"):
        end = max(project.order_date, min(project.delivery_date, today))
        span = max(1, (end - project.order_date).days)
        if not LaborCost.objects.filter(project=project).exists():
            for _ in range(rng.randint(2, 6)):
                when = project.order_date + timedelta(days=rng.randint(min(5, span), span))
                labor = LaborCost.objects.create(project=project, worker=rng.choice(field_workers), work_date=when,
                                                 description=rng.choice(DESCS), amount=money(project.total_price * D(str(rng.uniform(0.012, 0.028)))))
                post_labor_cost(labor)
                labour += 1
        if not ProjectExpense.objects.filter(project=project).exists():
            for _ in range(rng.randint(1, 3)):
                kind, text, lo, hi = rng.choice(EXPENSES)
                when = project.order_date + timedelta(days=rng.randint(min(3, span), span))
                expense = ProjectExpense.objects.create(project=project, expense_type=kind, amount=D(rng.randint(lo // 100, hi // 100) * 100),
                                                        description=text, expense_date=when, payment_method=rng.choice(["CASH", "CASH", "MOBILE"]),
                                                        approval_status="APPROVED", approved_by=owner, approved_at=at(when, 16))
                post_project_expense(expense)
                expenses += 1
    print("     labour rows:", labour, "expenses:", expenses)
step("labour and expenses", make_costs)

# --- production and product sales -----------------------------------------------------------
def store_with(material_rows):
    for store in (factory, main, *Warehouse.objects.exclude(pk__in=[factory.pk, main.pk])):
        if all(ms.quantity_in(material, store) >= quantity for material, quantity in material_rows):
            return store
    return None


def make_runs():
    chair, bench = Product.objects.get(name="Fiberglass chair"), Product.objects.get(name="Sauna bench, 2 m")
    plan = [(chair, rng.randint(8, 14), month_day(m)) for m in range(6, 0, -1) for _ in range(2)]
    plan += [(chair, pieces, day(-rng.randint(1, 24))) for pieces in (14, 16, 12, 18, 15, 16, 14, 12)]
    plan += [(bench, pieces, day(-rng.randint(1, 20))) for pieces in (8, 7, 9, 6)]
    made = 0
    for product, pieces, when in sorted(plan, key=lambda r: r[2]):
        store = store_with(product.recipe_for(pieces))
        if store is None:
            print("     no store holds the materials for", pieces, product.name)
            continue
        with transaction.atomic():
            run = ProductionRun(number=new_run_number(when), production_date=when, product=product, quantity_produced=D(pieces),
                                quantity_rejected=D(0), worker=production_worker, from_warehouse=store, to_warehouse=store, branch=addis,
                                created_by=owner, notes="Batch for stock")
            run.save()
            refill_from_recipe(run)
            confirm_production(run, user=owner)
        made += 1
    print("     runs confirmed:", made)
step("production runs", make_runs)

WALK_INS = ["Selam Hotel", "Bole Fitness", "Hawassa Lakeside Spa", "Almaz Residence", "Sheger Wellness", "Lideta Health Club",
            "Gondar Palace Hotel", "Jimma Sunrise Lodge", "Adama Rest House", "Bahir Dar Blue Nile Spa", "Kuriftu Family Home", "Yeka Hills Gym"]


def sell(when, *, customer=None, customer_name="", credit=False, chairs=0, benches=0, pay_share=None):
    chair, bench = Product.objects.get(name="Fiberglass chair"), Product.objects.get(name="Sauna bench, 2 m")
    lines = []
    for product, wanted in ((chair, chairs), (bench, benches)):
        available = ms.quantity_in(product.stock_item, factory)
        qty = min(D(wanted), available)
        if qty > 0:
            lines.append(ProductSaleLine(product=product, quantity=qty, unit_price=None))
    if not lines:
        return None
    sale = ProductSale(number=new_sale_number(when), sale_date=when, customer=customer, customer_name=customer_name if not customer else "",
                       branch=addis, warehouse=factory, settlement="CREDIT" if credit else "CASH",
                       money_account=None if credit else rng.choice([cash, bank, bank]), vat_treatment="INCLUDED", vat_rate=D("15"))
    with transaction.atomic():
        record_product_sale(sale, lines, user=owner)
        sale = ProductSale.objects.get(number=sale.number)
        if credit and pay_share:
            record_sale_payment(sale, ProductSalePayment(payment_date=min(when + timedelta(days=rng.randint(1, 5)), today),
                                                         amount=money(sale.total_amount * D(str(pay_share))), method="BANK", money_account=bank), user=owner)
    return sale


def make_sales():
    made = 0
    for m in range(6, 0, -1):
        for _ in range(rng.randint(2, 3)):
            if sell(month_day(m), customer_name=rng.choice(WALK_INS), chairs=rng.randint(3, 8)):
                made += 1
    credit_customers = list(Customer.objects.order_by("id")[10:40])
    rng.shuffle(credit_customers)
    for i in range(9):
        if sell(day(-rng.randint(0, 22)), customer_name=WALK_INS[i], chairs=rng.randint(3, 9), benches=rng.choice([0, 0, 1, 2])):
            made += 1
    for i, (share, chairs, benches) in enumerate([(0.5, 8, 2), (0.4, 6, 1), (0.6, 10, 0), (None, 6, 2), (None, 9, 1), (None, 5, 2)]):
        if sell(day(-rng.randint(0, 14)), customer=credit_customers[i], credit=True, chairs=chairs, benches=benches, pay_share=share):
            made += 1
    print("     sales recorded:", made)
step("product sales", make_sales)


def pending_items():
    heater = suppliers["Heater Supplier"]
    if not Purchase.objects.filter(purchase_date=today).exists():
        make_purchase(heater, today, [(materials["Steam generator 12 kW"], 2, 95000), (materials["Sauna heater 12 kW"], 2, 58000)], main,
                      receive=False, approve=False, note="Replacing the two low-stock heaters")
    if not Purchase.objects.filter(status="PENDING", approval_status="APPROVED").exists():
        make_purchase(suppliers["Merkato Tiles Depot"], day(-2), [(materials["Ceramic tile"], 400, 1190), (materials["Marble floor tile"], 80, 1780)], main,
                      receive=False, approve=True, note="Tiles for the January projects")
    project = Project.objects.filter(status="CONSTRUCTION").order_by("-order_date").first()
    if project and ProjectExpense.objects.filter(approval_status="PENDING").count() < 2:
        ProjectExpense.objects.create(project=project, expense_type="TRANSPORT", amount=D("6800"), description="Crane hire for the generator lift",
                                      expense_date=day(-1), payment_method="CASH", approval_status="PENDING")
step("pending items for the approvals page", pending_items)


def summary():
    active = Project.objects.exclude(status="CANCELLED")
    paid_active = Payment.objects.filter(project__in=active).aggregate(s=Sum("amount"))["s"] or 0
    print("customers", Customer.objects.count(), "| projects", Project.objects.count(), dict(Project.objects.values_list("status").annotate(c=Count("id"))))
    print("money received", Payment.objects.aggregate(s=Sum("amount"))["s"], "| payments", Payment.objects.count())
    print("active contracts", active.aggregate(s=Sum("total_price"))["s"], "| still to collect", (active.aggregate(s=Sum("total_price"))["s"] or 0) - paid_active)
    print("this month received", Payment.objects.filter(payment_date__gte=month_start(0)).aggregate(s=Sum("amount"))["s"])
    print("materials", Material.objects.count(), "| raw stock value", sum(m.current_stock * m.average_cost for m in Material.objects.filter(kind="RAW")))
    print("low", sum(1 for m in Material.objects.filter(kind="RAW") if m.minimum_stock and 0 < m.current_stock <= m.minimum_stock),
          "out", Material.objects.filter(kind="RAW", current_stock__lte=0).count())
    print("materials used", sum(i.quantity * i.unit_cost for i in MaterialIssueItem.objects.filter(issue__status="APPROVED")),
          "| labour", LaborCost.objects.aggregate(s=Sum("amount"))["s"], "| expenses", ProjectExpense.objects.filter(approval_status="APPROVED").aggregate(s=Sum("amount"))["s"])
    print("purchases", Purchase.objects.count(), "| stock transactions", StockTransaction.objects.count(), "| issues", MaterialIssue.objects.count())
    print("runs this month", ProductionRun.objects.filter(status="CONFIRMED", production_date__gte=month_start(0)).aggregate(n=Count("id"), p=Sum("quantity_produced")))
    print("finished pieces", Material.objects.filter(kind="FINISHED").aggregate(p=Sum("current_stock"))["p"],
          "| sales this month", ProductSale.objects.filter(status="CONFIRMED", sale_date__gte=month_start(0)).aggregate(n=Count("id"), t=Sum("total_amount")))
step("summary", summary)
