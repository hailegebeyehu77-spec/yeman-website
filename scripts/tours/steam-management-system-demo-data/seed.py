"""Fictional sample data for the throwaway Steam Management System demo (video only)."""
from datetime import date, timedelta
from decimal import Decimal as D
from django.contrib.auth import get_user_model
from django.utils import timezone
from customers.models import Customer
from projects.models import (LaborCost, Material, MaterialIssue, MaterialIssueItem, Payment, Project, ProjectExpense,
                             ProjectProgress, Purchase, PurchaseItem, SalaryPayment, SteamBathDetail, StockAdjustment,
                             StockTransaction, Supplier, Worker)

owner = get_user_model().objects.get(username="demo-owner")
today = date.today()
day = lambda n: today + timedelta(days=n)

def step(name, fn):
    try:
        fn(); print("ok  ", name)
    except Exception as error:
        print("FAIL", name, "->", repr(error)[:300])

customers = [
    ("Hanna Bekele", "0911 000 101", "hanna@example.com", "Bole, Addis Ababa"),
    ("Dawit Alemu", "0911 000 102", "", "CMC, Addis Ababa"),
    ("Blue Nile Hotel", "0911 000 103", "stay@example.com", "Bahir Dar"),
    ("Sara Mekonnen", "0911 000 104", "", "Hawassa"),
    ("Yonas Tadesse", "0911 000 105", "yonas@example.com", "Adama"),
    ("Green Hills Resort", "0911 000 106", "", "Bishoftu"),
    ("Lemlem Haile", "0911 000 107", "", "Kazanchis, Addis Ababa"),
    ("Mekdes Girma", "0911 000 108", "mekdes@example.com", "Sarbet, Addis Ababa"),
    ("Selam Fitness Centre", "0911 000 109", "", "Megenagna, Addis Ababa"),
    ("Abel Kassa", "0911 000 110", "", "Ayat, Addis Ababa"),
]
C = {}
def make_customers():
    for name, phone, email, address in customers:
        C[name], _ = Customer.objects.get_or_create(phone=phone, defaults=dict(name=name, email=email or None, address=address))
step("customers", make_customers)

# number, customer, type, material, ordered (days ago), delivery (days from today), status, price
projects = [
    ("PRJ-S041", "Hanna Bekele", "STEAM", "FIBERGLASS", 150, -95, "COMPLETED", "185000"),
    ("PRJ-S042", "Blue Nile Hotel", "SAUNA", "FINLAND_WOOD", 130, -60, "COMPLETED", "420000"),
    ("PRJ-S043", "Dawit Alemu", "MOROCCO", "CERAMIC", 95, -30, "COMPLETED", "260000"),
    ("PRJ-S044", "Sara Mekonnen", "STEAM", "CERAMIC", 70, 5, "INSTALLATION", "210000"),
    ("PRJ-S045", "Green Hills Resort", "SAUNA", "AUSTRALIAN_WOOD", 55, 20, "CONSTRUCTION", "385000"),
    ("PRJ-S046", "Yonas Tadesse", "SHOWER", "", 40, 25, "CONSTRUCTION", "96000"),
    ("PRJ-S047", "Lemlem Haile", "WOOD", "FINLAND_WOOD", 24, 40, "MATERIAL", "150000"),
    ("PRJ-S048", "Selam Fitness Centre", "STEAM", "FIBERGLASS", 12, 55, "MATERIAL", "265000"),
    ("PRJ-S049", "Mekdes Girma", "MOROCCO", "CERAMIC", 6, 70, "DEPOSIT", "240000"),
    ("PRJ-S050", "Abel Kassa", "SAUNA", "FINLAND_WOOD", 2, 75, "DEPOSIT", "320000"),
]
P = {}
def make_projects():
    for number, cust, ptype, mtype, ago, deliver, status, price in projects:
        p = Project.objects.filter(project_number=number).first()
        if not p:
            p = Project(project_number=number, customer=C[cust], project_type=ptype, material_type=mtype,
                        order_date=day(-ago), delivery_date=day(deliver), status=status, total_price=D(price),
                        notes="Site visit done; measurements confirmed with the customer.")
            p.save()
        P[number] = p
        if ptype == "STEAM" and not SteamBathDetail.objects.filter(project=p).exists():
            SteamBathDetail.objects.create(project=p, seats=4 if "Centre" not in cust else 8, length=D("2.40"), width=D("1.80"),
                                           height=D("2.20"), steam_type=mtype if mtype in ("FIBERGLASS", "CERAMIC") else "FIBERGLASS")
step("projects", make_projects)

def make_payments():
    if Payment.objects.exists():
        return
    methods = ["BANK", "CASH", "MOBILE"]
    for i, (number, cust, ptype, mtype, ago, deliver, status, price) in enumerate(projects):
        p, total = P[number], D(price)
        Payment.objects.create(project=p, amount=(total * D("0.5")).quantize(D("1")), payment_date=day(-ago + 1), stage="DEPOSIT",
                               method=methods[i % 3], notes="Deposit on signing")
        if status in ("CONSTRUCTION", "INSTALLATION", "COMPLETED"):
            Payment.objects.create(project=p, amount=(total * D("0.3")).quantize(D("1")), payment_date=day(-ago + 20),
                                   stage="CONSTRUCTION", method=methods[(i + 1) % 3], notes="Construction stage")
        if status == "COMPLETED":
            Payment.objects.create(project=p, amount=(total * D("0.2")).quantize(D("1")), payment_date=day(deliver + 2),
                                   stage="FINAL", method="BANK", notes="Final payment after handover")
step("payments", make_payments)

workers = [("Tesfaye Lemma", "0911 000 201", "STEAM", "9500"), ("Abebe Worku", "0911 000 202", "SAUNA", "9000"),
           ("Kidist Assefa", "0911 000 203", "MOROCCO", "8800"), ("Getachew Bogale", "0911 000 204", "WOOD", "8500"),
           ("Mulu Tsegaye", "0911 000 205", "STEAM_SAUNA", "11000"), ("Henok Desta", "0911 000 206", "MULTI", "12000")]
W = {}
def make_workers():
    for name, phone, spec, salary in workers:
        W[name], _ = Worker.objects.get_or_create(full_name=name, defaults=dict(phone=phone, specialty=spec, monthly_salary=D(salary)))
    if not LaborCost.objects.exists():
        rows = [("PRJ-S044", "Tesfaye Lemma", -8, "Steam room tiling", "6500"), ("PRJ-S044", "Mulu Tsegaye", -6, "Generator fitting", "4200"),
                ("PRJ-S045", "Abebe Worku", -10, "Bench frame", "7800"), ("PRJ-S045", "Henok Desta", -4, "Heater wiring", "5200"),
                ("PRJ-S046", "Henok Desta", -3, "Shower glass fitting", "3500"), ("PRJ-S043", "Kidist Assefa", -40, "Marble finishing", "9000")]
        for number, worker, d, desc, amount in rows:
            LaborCost.objects.create(project=P[number], worker=W[worker], work_date=day(d), description=desc, amount=D(amount))
    if not SalaryPayment.objects.exists():
        first = today.replace(day=1)
        last_month = (first - timedelta(days=1)).replace(day=1)
        for name, phone, spec, salary in workers[:4]:
            SalaryPayment.objects.create(worker=W[name], salary_month=last_month, payment_date=first + timedelta(days=2), amount=D(salary))
step("workers, labour and salaries", make_workers)

suppliers = [("Habesha Building Supplies", "Meseret Alemu", "0911 000 301", "Merkato, Addis Ababa"),
             ("Addis Timber Trading", "Fikru Tesfaye", "0911 000 302", "Kality, Addis Ababa"),
             ("Nile Sanitary Imports", "Rahel Mulugeta", "0911 000 303", "Gerji, Addis Ababa")]
SP = {}
materials = [  # name, unit, stock, minimum, price, supplier
    ("Cedar bench boards", "PIECE", "120", "50", "350", "Addis Timber Trading"),
    ("Finnish spruce panel", "PANEL", "36", "40", "1250", "Addis Timber Trading"),
    ("Fibreglass sheet 2 m", "SHEET", "28", "20", "2400", "Habesha Building Supplies"),
    ("Ceramic wall tile", "M2", "210", "80", "650", "Habesha Building Supplies"),
    ("Marble floor tile", "M2", "64", "60", "1800", "Habesha Building Supplies"),
    ("Steam generator 9 kW", "PIECE", "3", "2", "48000", "Nile Sanitary Imports"),
    ("Sauna heater 8 kW", "PIECE", "1", "2", "36500", "Nile Sanitary Imports"),
    ("Tempered glass door", "PIECE", "5", "3", "14500", "Nile Sanitary Imports"),
    ("Waterproof membrane", "ROLL", "14", "10", "3200", "Habesha Building Supplies"),
    ("Tile adhesive 25 kg", "BAG", "42", "30", "480", "Habesha Building Supplies"),
    ("LED strip, warm white", "ROLL", "9", "6", "950", "Nile Sanitary Imports"),
    ("Aromatherapy dispenser", "PIECE", "4", "2", "6800", "Nile Sanitary Imports"),
]
M = {}
def make_stock():
    for name, contact, phone, address in suppliers:
        SP[name], _ = Supplier.objects.get_or_create(company_name=name, defaults=dict(contact_person=contact, phone=phone, address=address))
    for name, unit, stock, minimum, price, sup in materials:
        M[name], _ = Material.objects.get_or_create(name=name, defaults=dict(unit=unit, current_stock=D(stock), minimum_stock=D(minimum),
                                                                            purchase_price=D(price), supplier=SP[sup]))
step("suppliers and materials", make_stock)

def make_purchases():
    if Purchase.objects.exists():
        return
    now = timezone.now()
    rows = [("PO-2041", "Habesha Building Supplies", -32, "HBS-7781", "RECEIVED", "APPROVED", True,
             [("Ceramic wall tile", "120", "640"), ("Tile adhesive 25 kg", "30", "470")]),
            ("PO-2042", "Nile Sanitary Imports", -21, "NSI-1190", "RECEIVED", "APPROVED", True,
             [("Steam generator 9 kW", "2", "47500"), ("Tempered glass door", "3", "14200")]),
            ("PO-2043", "Addis Timber Trading", -5, "ATT-0456", "PENDING", "APPROVED", False,
             [("Finnish spruce panel", "40", "1230"), ("Cedar bench boards", "60", "340")]),
            ("PO-2044", "Nile Sanitary Imports", -1, "", "PENDING", "PENDING", False,
             [("Sauna heater 8 kW", "2", "36000"), ("LED strip, warm white", "6", "940")])]
    for number, sup, d, inv, status, approval, updated, items in rows:
        purchase = Purchase.objects.create(purchase_number=number, supplier=SP[sup], purchase_date=day(d), invoice_number=inv, status=status,
                                           stock_updated=updated, approval_status=approval,
                                           approved_by=owner if approval == "APPROVED" else None,
                                           approved_at=now - timedelta(days=-d) if approval == "APPROVED" else None)
        for mname, qty, price in items:
            PurchaseItem.objects.create(purchase=purchase, material=M[mname], quantity=D(qty), unit_price=D(price))
            if updated:
                StockTransaction.objects.create(material=M[mname], transaction_type="PURCHASE", quantity=D(qty), transaction_date=day(d),
                                                reference=number, created_by=owner)
step("purchases", make_purchases)

def make_requests():
    now = timezone.now()
    if not MaterialIssue.objects.exists():
        issue = MaterialIssue.objects.create(project=P["PRJ-S045"], issue_date=day(-1), issued_by=owner, status="PENDING",
                                             notes="Bench and wall panels for the Green Hills sauna")
        MaterialIssueItem.objects.create(issue=issue, material=M["Cedar bench boards"], quantity=D("40"), unit_cost=D("350"))
        MaterialIssueItem.objects.create(issue=issue, material=M["Finnish spruce panel"], quantity=D("12"), unit_cost=D("1250"))
        done = MaterialIssue.objects.create(project=P["PRJ-S044"], issue_date=day(-9), issued_by=owner, status="APPROVED",
                                            approved_by=owner, approved_at=now - timedelta(days=9), notes="Steam room tiling")
        MaterialIssueItem.objects.create(issue=done, material=M["Ceramic wall tile"], quantity=D("38"), unit_cost=D("650"))
        StockTransaction.objects.create(material=M["Ceramic wall tile"], transaction_type="ISSUE", quantity=D("38"), transaction_date=day(-9),
                                        project=P["PRJ-S044"], reference="Issue #2", created_by=owner)
    if not StockAdjustment.objects.exists():
        StockAdjustment.objects.create(material=M["Marble floor tile"], quantity=D("-6"), reference="Stock count", adjustment_date=day(-2),
                                       created_by=owner, notes="Six tiles broken in the store", approval_status="PENDING")
    if not ProjectExpense.objects.exists():
        rows = [("PRJ-S045", "TRANSPORT", "4500", "Truck to Bishoftu site", -3, "PENDING"),
                ("PRJ-S044", "TOOLS", "2800", "Tile cutter blades", -7, "APPROVED"),
                ("PRJ-S046", "FOOD", "1200", "Site crew lunch, two days", -2, "PENDING"),
                ("PRJ-S043", "REPAIR", "3600", "Generator valve replacement", -35, "APPROVED")]
        for number, etype, amount, desc, d, approval in rows:
            ProjectExpense.objects.create(project=P[number], expense_type=etype, amount=D(amount), description=desc, expense_date=day(d),
                                          approval_status=approval, approved_by=owner if approval == "APPROVED" else None,
                                          approved_at=now if approval == "APPROVED" else None)
    if not ProjectProgress.objects.exists():
        for number in ("PRJ-S044", "PRJ-S045", "PRJ-S046"):
            ProjectProgress.objects.create(project=P[number], status=P[number].status, updated_by=owner, notes="Progress reviewed on site")
step("issues, adjustments, expenses", make_requests)

print("summary:", {m.__name__: m.objects.count() for m in (Customer, Project, Payment, Worker, Material, Purchase, MaterialIssue, ProjectExpense)})
