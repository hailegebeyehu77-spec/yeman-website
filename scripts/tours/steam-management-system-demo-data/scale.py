"""Bigger fictional history for the throwaway Steam Management System demo (video only).

Run after seed.py:  manage.py shell < scale.py
Never run it against a live database.
"""
import random
from datetime import date, datetime, time, timedelta
from decimal import ROUND_UP, Decimal as D

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Count, Sum
from django.utils import timezone

from customers.models import Customer
from projects.models import (LaborCost, Material, MaterialIssue, MaterialIssueItem, Payment, Project, ProjectExpense,
                             ProjectMaterialEstimate, Purchase, PurchaseItem, StockTransaction, Supplier, Worker)

rng = random.Random(41)
owner = get_user_model().objects.get(username="demo-owner")
today = date.today()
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


workers = list(Worker.objects.order_by("id"))
suppliers = {s.company_name: s for s in Supplier.objects.all()}

# name, unit, price, supplier, target stock, minimum
CATALOGUE = [
    ("Cedar bench boards", "PIECE", 350, "Addis Timber Trading", 520, 150),
    ("Aspen bench boards", "PIECE", 420, "Addis Timber Trading", 300, 80),
    ("Pine board", "M2", 900, "Addis Timber Trading", 140, 40),
    ("Finnish spruce panel", "PANEL", 1250, "Addis Timber Trading", 320, 80),
    ("Insulation foil roll", "ROLL", 1900, "Addis Timber Trading", 40, 10),
    ("Mineral wool batt", "BAG", 640, "Addis Timber Trading", 120, 30),
    ("Fibreglass sheet 2 m", "SHEET", 2400, "Habesha Building Supplies", 90, 20),
    ("Ceramic wall tile", "M2", 650, "Habesha Building Supplies", 1800, 300),
    ("Marble floor tile", "M2", 1800, "Habesha Building Supplies", 420, 100),
    ("Waterproof membrane", "ROLL", 3200, "Habesha Building Supplies", 50, 10),
    ("Tile adhesive 25 kg", "BAG", 480, "Habesha Building Supplies", 260, 60),
    ("Grout 5 kg", "BAG", 260, "Habesha Building Supplies", 140, 40),
    ("Epoxy sealant", "PIECE", 950, "Habesha Building Supplies", 60, 15),
    ("PVC drain pipe 3 m", "PIECE", 210, "Habesha Building Supplies", 200, 50),
    ("Copper pipe 15 mm", "PIECE", 380, "Habesha Building Supplies", 300, 80),
    ("Steam generator 9 kW", "PIECE", 48000, "Nile Sanitary Imports", 4, 2),
    ("Steam generator 6 kW", "PIECE", 42000, "Nile Sanitary Imports", 3, 2),
    ("Sauna heater 8 kW", "PIECE", 36500, "Nile Sanitary Imports", 4, 2),
    ("Sauna heater 6 kW", "PIECE", 29500, "Nile Sanitary Imports", 4, 2),
    ("Tempered glass door", "PIECE", 14500, "Nile Sanitary Imports", 12, 3),
    ("LED strip, warm white", "ROLL", 950, "Nile Sanitary Imports", 30, 6),
    ("Aromatherapy dispenser", "PIECE", 6800, "Nile Sanitary Imports", 7, 2),
    ("Digital control panel", "PIECE", 12500, "Nile Sanitary Imports", 8, 3),
    ("Steam nozzle set", "PIECE", 2800, "Nile Sanitary Imports", 12, 4),
    ("Shower tray 90x90", "PIECE", 6200, "Nile Sanitary Imports", 8, 3),
    ("Shower mixer set", "PIECE", 4800, "Nile Sanitary Imports", 10, 3),
    ("Rain shower head", "PIECE", 3900, "Nile Sanitary Imports", 12, 4),
]
materials, prices, supplier_of = {}, {}, {}


def make_materials():
    for name, unit, price, sup, target, minimum in CATALOGUE:
        material, created = Material.objects.get_or_create(name=name, defaults=dict(
            unit=unit, current_stock=D(0), minimum_stock=D(minimum), purchase_price=D(price), supplier=suppliers[sup]))
        if not created:
            material.minimum_stock = D(minimum)
            material.save(update_fields=["minimum_stock"])
        materials[name], prices[name], supplier_of[name] = material, price, sup
step("materials", make_materials)

KIND_FACTOR = {"HOTEL": 1.6, "RESORT": 1.8, "CLUB": 1.3, "SPA": 1.4, "HOME": 1.0, "OFFICE": 1.2, "LODGE": 1.4}
CUSTOMERS = [
    ("Meron Tadesse", "HOME", "Bole, Addis Ababa"), ("Biniam Getachew", "HOME", "CMC, Addis Ababa"), ("Rahel Yohannes", "HOME", "Gerji, Addis Ababa"),
    ("Samuel Worku", "HOME", "Ayat, Addis Ababa"), ("Kalkidan Fikre", "HOME", "Summit, Addis Ababa"), ("Nahom Abera", "HOME", "Lebu, Addis Ababa"),
    ("Harmony Hotel Bole", "HOTEL", "Bole, Addis Ababa"), ("Sheger Wellness Spa", "SPA", "Kazanchis, Addis Ababa"), ("Abay Sports Club", "CLUB", "Megenagna, Addis Ababa"),
    ("Tabor Hill Guest House", "HOTEL", "Hawassa"), ("Lake Langano Eco Lodge", "LODGE", "Langano"), ("Adama Sunshine Resort", "RESORT", "Adama"),
    ("Bahir Dar Blue Nile Spa", "SPA", "Bahir Dar"), ("Gondar Fasil Lodge", "LODGE", "Gondar"), ("Jimma Sunrise Hotel", "HOTEL", "Jimma"),
    ("Dire Dawa Palace Hotel", "HOTEL", "Dire Dawa"), ("Bishoftu Crater Lake Resort", "RESORT", "Bishoftu"), ("Zemen Tower Offices", "OFFICE", "Kazanchis, Addis Ababa"),
    ("Lideta Health Club", "CLUB", "Lideta, Addis Ababa"), ("Entoto Eco Spa", "SPA", "Entoto, Addis Ababa"), ("Meskel Flower Hotel", "HOTEL", "Meskel Flower, Addis Ababa"),
    ("Piassa Heritage Hotel", "HOTEL", "Piassa, Addis Ababa"), ("Tsion Bekele", "HOME", "Old Airport, Addis Ababa"), ("Eyob Mengistu", "HOME", "Sarbet, Addis Ababa"),
    ("Hirut Desta", "HOME", "Bole Rwanda, Addis Ababa"), ("Fitsum Alemayehu", "HOME", "Yeka, Addis Ababa"), ("Selamawit Girma", "HOME", "Gurd Shola, Addis Ababa"),
    ("Jemo Towers Gym", "CLUB", "Jemo, Addis Ababa"), ("Mexico Square Hotel", "HOTEL", "Mexico, Addis Ababa"), ("Sululta Highland Lodge", "LODGE", "Sululta"),
    ("Debre Birhan Mountain Resort", "RESORT", "Debre Birhan"), ("Harar Jugol Boutique Hotel", "HOTEL", "Harar"), ("Arba Minch Paradise Lodge", "LODGE", "Arba Minch"),
    ("Shashemene Rift Hotel", "HOTEL", "Shashemene"), ("Wolaita Sodo Grand Hotel", "HOTEL", "Wolaita Sodo"), ("Ziway Lakeshore Resort", "RESORT", "Ziway"),
    ("Henok Tesfaye", "HOME", "Bole Bulbula, Addis Ababa"), ("Mahlet Kebede", "HOME", "Lafto, Addis Ababa"), ("Dagim Solomon", "HOME", "Kality, Addis Ababa"),
    ("Ambo Mineral Springs Hotel", "HOTEL", "Ambo"), ("Nazret Executive Apartments", "OFFICE", "Adama"), ("Hosaena Central Hotel", "HOTEL", "Hosaena"),
]
customers = {}


def make_customers():
    for i, (name, kind, address) in enumerate(CUSTOMERS):
        customers[name], _ = Customer.objects.get_or_create(phone=f"0911 000 {111 + i}", defaults=dict(name=name, email=None, address=address))
step("customers", make_customers)

HISTORY = {18: 1, 17: 1, 16: 2, 15: 2, 14: 2, 13: 2, 12: 3, 11: 3, 10: 3, 9: 3, 8: 4, 7: 4, 6: 4, 5: 4, 4: 4, 3: 4, 2: 4, 1: 4}
TYPE_W = [("STEAM", 36), ("SAUNA", 30), ("MOROCCO", 14), ("WOOD", 12), ("SHOWER", 8)]
TYPE_RANGE = {"STEAM": (180000, 650000), "SAUNA": (200000, 600000), "MOROCCO": (180000, 480000), "WOOD": (90000, 280000), "SHOWER": (60000, 160000)}
TYPICAL = {"STEAM": 380000, "SAUNA": 380000, "MOROCCO": 320000, "WOOD": 180000, "SHOWER": 110000}
FINISH = {"STEAM": ["FIBERGLASS", "CERAMIC"], "SAUNA": ["FINLAND_WOOD", "FINLAND_WOOD", "AUSTRALIAN_WOOD"], "MOROCCO": ["CERAMIC"], "WOOD": ["FINLAND_WOOD"], "SHOWER": [""]}
SHARE = Payment.PAYMENT_PERCENTAGES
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
    notes = {"DEPOSIT": "Deposit on signing", "CONSTRUCTION": "Construction stage", "FINAL": "Final payment after handover"}
    for stage in stages:
        if stage == "DEPOSIT":
            when = project.order_date + timedelta(days=rng.randint(0, 3))
        elif stage == "CONSTRUCTION":
            when = project.order_date + timedelta(days=rng.randint(28, 42))
        else:
            when = project.delivery_date + timedelta(days=rng.randint(0, 6))
        when = max(project.order_date, min(when, today))
        Payment.objects.create(project=project, amount=(project.total_price * SHARE[stage]).quantize(D("0.01")), payment_date=when,
                               stage=stage, method=rng.choices(["BANK", "CASH", "MOBILE"], weights=[6, 3, 2])[0], notes=notes[stage])


def make_projects():
    dates = sorted(month_day(m) for m, n in HISTORY.items() for _ in range(n))
    numbers = [f"PRJ-S{n:03d}" for n in range(1, 41)] + [f"PRJ-S{n:03d}" for n in range(51, 51 + len(dates) - 40)]
    specs = list(zip(numbers, dates))
    specs += list(zip([f"PRJ-S{n:03d}" for n in range(69, 73)], [day(-3), day(-6), day(-10), day(-15)]))
    for index, (number, order_date) in enumerate(specs):
        if Project.objects.filter(project_number=number).exists():
            continue
        name, kind, address = rng.choice(CUSTOMERS)
        ptype = rng.choices([t for t, _ in TYPE_W], weights=[w for _, w in TYPE_W])[0]
        lo, hi = TYPE_RANGE[ptype]
        price = int(round(rng.uniform(lo, hi) * KIND_FACTOR[kind] / 5000)) * 5000
        age = (today - order_date).days
        status = "CANCELLED" if index == 9 else status_for(age)
        if status == "COMPLETED":
            delivery = order_date + timedelta(days=rng.randint(55, max(56, min(100, age - 1))))
        else:
            delivery = order_date + timedelta(days=rng.randint(70, 120))
        with transaction.atomic():
            project = Project(project_number=number, customer=customers[name], project_type=ptype, material_type=rng.choice(FINISH[ptype]),
                              order_date=order_date, delivery_date=delivery, status=status, total_price=D(price),
                              notes="Site visit done; measurements confirmed with the customer.")
            project.save()
            Project.objects.filter(pk=project.pk).update(created_at=at(order_date, rng.randint(8, 17)))
            pay(project, stages_for(status, age))
        new_projects.append(project)
    print("     projects created:", len(new_projects))
step("projects and payments", make_projects)

BOM = {
    "STEAM": [("Ceramic wall tile", 40), ("Steam generator 9 kW", 1), ("Tempered glass door", 1), ("Waterproof membrane", 3), ("Tile adhesive 25 kg", 14),
              ("Steam nozzle set", 1), ("Digital control panel", 1), ("Copper pipe 15 mm", 18)],
    "SAUNA": [("Finnish spruce panel", 34), ("Cedar bench boards", 36), ("Sauna heater 8 kW", 1), ("LED strip, warm white", 2), ("Insulation foil roll", 2),
              ("Mineral wool batt", 8), ("Tempered glass door", 1)],
    "MOROCCO": [("Marble floor tile", 22), ("Ceramic wall tile", 30), ("Tile adhesive 25 kg", 16), ("Grout 5 kg", 8), ("Waterproof membrane", 2),
                ("Steam generator 6 kW", 1), ("Epoxy sealant", 3)],
    "WOOD": [("Finnish spruce panel", 24), ("Pine board", 12), ("Aspen bench boards", 10), ("Epoxy sealant", 2)],
    "SHOWER": [("Shower tray 90x90", 1), ("Shower mixer set", 1), ("Rain shower head", 1), ("Tempered glass door", 1), ("PVC drain pipe 3 m", 4), ("Epoxy sealant", 2)],
}


def bill_for(project):
    size = float(project.total_price) / TYPICAL[project.project_type]
    rows = []
    for name, base in BOM[project.project_type]:
        if project.project_type == "SAUNA" and name == "Sauna heater 8 kW" and size < 0.8:
            name = "Sauna heater 6 kW"
        qty = (2 if size >= 1.8 else 1) if base == 1 else max(1, int(round(base * size * rng.uniform(0.85, 1.15))))
        rows.append((name, qty))
    return rows


bills, issue_plan, demand = {}, [], {}


def plan():
    for project in Project.objects.exclude(status="CANCELLED").order_by("order_date"):
        rows = bill_for(project)
        bills[project.pk] = rows
        if not ProjectMaterialEstimate.objects.filter(project=project).exists():
            for name, qty in rows:
                ProjectMaterialEstimate.objects.create(project=project, material=materials[name], estimated_quantity=D(qty))
        if project.status in ("CONSTRUCTION", "INSTALLATION", "COMPLETED") and not MaterialIssue.objects.filter(project=project, status="APPROVED").exists():
            when = max(project.order_date, min(project.order_date + timedelta(days=rng.randint(10, 30)), today))
            used = [(name, max(1, int(round(qty * rng.uniform(0.8, 1.0))))) for name, qty in rows]
            for name, qty in used:
                demand[name] = demand.get(name, 0) + qty
            issue_plan.append((project, used, when))
    print("     estimates for", len(bills), "projects; issues planned:", len(issue_plan))
step("estimates and issue plan", plan)

PREFIX = {"Habesha Building Supplies": "HBS", "Addis Timber Trading": "ATT", "Nile Sanitary Imports": "NSI"}
purchase_counter = [1960]


def make_purchase(sup, pdate, items, *, received=True, approved=True):
    purchase_counter[0] += 1
    with transaction.atomic():
        purchase = Purchase.objects.create(purchase_number=f"PO-{purchase_counter[0]}", supplier=suppliers[sup], purchase_date=pdate,
                                           invoice_number=f"{PREFIX[sup]}-{rng.randint(1000, 9999)}" if received else "",
                                           status="RECEIVED" if received else "PENDING", stock_updated=received,
                                           approval_status="APPROVED" if approved else "PENDING",
                                           approved_by=owner if approved else None, approved_at=at(pdate, 11) if approved else None)
        for material, qty, price in items:
            PurchaseItem.objects.create(purchase=purchase, material=material, quantity=D(qty), unit_price=D(price))
            if received:
                StockTransaction.objects.create(material=material, transaction_type="PURCHASE", quantity=D(qty), transaction_date=pdate,
                                                reference=purchase.purchase_number, created_by=owner)
                Material.objects.filter(pk=material.pk).update(current_stock=material.current_stock + D(qty))
                material.refresh_from_db()
    return purchase


def make_purchases():
    lots = []
    for name, unit, price, sup, target, minimum in CATALOGUE:
        material = materials[name]
        total = D(demand.get(name, 0)) + D(target) - material.current_stock
        if total <= 0:
            continue
        value = float(total) * price
        k = 1 if total <= 2 else (2 if value < 120000 else (3 if value < 500000 else rng.randint(4, 6)))
        months = sorted(rng.sample(range(0, 19), k), reverse=True)
        if months[0] < 10:
            months[0] = rng.randint(10, 18)
        base = (total / k).quantize(D("1"), rounding=ROUND_UP)
        left = total
        for m in months:
            qty = min(base, left)
            left -= qty
            if qty > 0:
                lots.append((m, sup, name, qty))
    groups = {}
    for m, sup, name, qty in lots:
        groups.setdefault((m, sup), []).append((name, qty))
    made = 0
    for (m, sup), rows in sorted(groups.items(), key=lambda g: -g[0][0]):
        pdate = min(month_day(m), day(-3))
        make_purchase(sup, pdate, [(materials[name], qty, int(round(prices[name] * rng.uniform(0.95, 1.06)))) for name, qty in rows])
        made += 1
    print("     purchases:", made)
step("purchases", make_purchases)


def make_issues():
    made = 0
    for project, rows, when in issue_plan:
        with transaction.atomic():
            issue = MaterialIssue.objects.create(project=project, issue_date=when, issued_by=owner, status="APPROVED", approved_by=owner,
                                                 approved_at=at(when, 14), notes=f"Materials for {project.project_number}")
            for name, qty in rows:
                material = Material.objects.get(pk=materials[name].pk)
                qty = min(D(qty), material.current_stock)
                if qty <= 0:
                    continue
                MaterialIssueItem.objects.create(issue=issue, material=material, quantity=qty, unit_cost=material.purchase_price)
                StockTransaction.objects.create(material=material, transaction_type="ISSUE", quantity=qty, transaction_date=when, project=project,
                                                reference=f"Issue #{issue.id}", created_by=owner)
                Material.objects.filter(pk=material.pk).update(current_stock=material.current_stock - qty)
        made += 1
    print("     issues approved:", made)
step("material issues", make_issues)

DESCS = ["Site preparation", "Wall and floor tiling", "Wood panelling", "Heater installation", "Steam generator installation",
         "Plumbing and drainage", "Electrical wiring", "Glass door fitting", "Bench carpentry", "Finishing and handover"]
EXPENSES = [("TRANSPORT", "Transport of materials to site", 3500, 12000), ("FOOD", "Site crew meals", 1200, 4500),
            ("TOOLS", "Blades, bits and consumables", 1800, 9000), ("REPAIR", "Tool repair", 1500, 6000)]


def make_costs():
    labour = expenses = 0
    for project in Project.objects.exclude(status__in=["DEPOSIT", "CANCELLED"]).order_by("order_date"):
        end = max(project.order_date, min(project.delivery_date, today))
        span = max(1, (end - project.order_date).days)
        if not LaborCost.objects.filter(project=project).exists():
            for _ in range(rng.randint(2, 5)):
                LaborCost.objects.create(project=project, worker=rng.choice(workers), work_date=project.order_date + timedelta(days=rng.randint(min(5, span), span)),
                                         description=rng.choice(DESCS), amount=money(project.total_price * D(str(rng.uniform(0.014, 0.03)))))
                labour += 1
        if not ProjectExpense.objects.filter(project=project).exists():
            for _ in range(rng.randint(1, 2)):
                kind, text, lo, hi = rng.choice(EXPENSES)
                when = project.order_date + timedelta(days=rng.randint(min(3, span), span))
                ProjectExpense.objects.create(project=project, expense_type=kind, amount=D(rng.randint(lo // 100, hi // 100) * 100), description=text,
                                              expense_date=when, approval_status="APPROVED", approved_by=owner, approved_at=at(when, 16))
                expenses += 1
    print("     labour rows:", labour, "expenses:", expenses)
step("labour and expenses", make_costs)


def pending_items():
    if not Purchase.objects.filter(purchase_date=today).exists():
        make_purchase("Nile Sanitary Imports", today, [(materials["Steam generator 9 kW"], 2, 47800), (materials["Digital control panel"], 3, 12400)],
                      received=False, approved=False)
    project = Project.objects.filter(status="CONSTRUCTION").order_by("-order_date").first()
    if project and ProjectExpense.objects.filter(approval_status="PENDING").count() < 3:
        ProjectExpense.objects.create(project=project, expense_type="TRANSPORT", amount=D("6800"), description="Crane hire for the generator lift",
                                      expense_date=day(-1), approval_status="PENDING")
step("pending items", pending_items)


def summary():
    print("customers", Customer.objects.count(), "| projects", Project.objects.count(), dict(Project.objects.values_list("status").annotate(c=Count("id"))))
    print("revenue", Payment.objects.aggregate(s=Sum("amount"))["s"], "| payments", Payment.objects.count(), "| project value", Project.objects.aggregate(s=Sum("total_price"))["s"])
    print("outstanding", sum(p.remaining_balance for p in Project.objects.all()))
    print("material cost", sum(p.total_material_cost for p in Project.objects.all()), "| labour", LaborCost.objects.aggregate(s=Sum("amount"))["s"],
          "| expenses", ProjectExpense.objects.aggregate(s=Sum("amount"))["s"])
    print("materials", Material.objects.count(), "| stock value", sum(m.current_stock * m.purchase_price for m in Material.objects.all()),
          "| low", sum(1 for m in Material.objects.all() if m.minimum_stock and 0 < m.current_stock <= m.minimum_stock), "| out", Material.objects.filter(current_stock__lte=0).count())
    print("purchases", Purchase.objects.count(), "| stock transactions", StockTransaction.objects.count(), "| issues", MaterialIssue.objects.count())
step("summary", summary)
