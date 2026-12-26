"""Fill the throwaway sample database with fictional activity for screenshots."""
from datetime import timedelta
from decimal import Decimal as D

from django.contrib.auth import get_user_model
from django.utils import timezone

from core.models import Branch
from core.numbering import next_number
from customers.models import Customer
from finance.postings import post_project_expense
from fixedassets.models import Asset
from hr.models import EmploymentContract, LeaveRequest
from hr.services import create_payroll, record_attendance
from inventory.models import StockLevel, Warehouse
from projects.models import (LaborCost, Material, MaterialIssue, MaterialIssueItem, Payment, ProductTemplate, Project,
                             ProjectExpense, Purchase, PurchaseItem, StockAdjustment, Supplier, Worker)
from purchasing.models import PurchaseRequest, PurchaseRequestItem
from sales.models import Lead, Quotation, QuotationLine
from sales.services import record_customer_payment
from sitework.models import BudgetLine, ProjectTask, budget_categories

owner = get_user_model().objects.get(username="demo-owner")
today = timezone.localdate()
day = lambda n: today + timedelta(days=n)


def step(name, fn):
    try:
        fn()
        print("ok  ", name)
    except Exception as error:  # keep going: each block is independent
        print("FAIL", name, "->", repr(error)[:400])


def rename():
    for model, field in ((Branch, "name"), (Supplier, "company_name"), (Material, "name"), (ProductTemplate, "name"),
                         (Customer, "name"), (Worker, "full_name"), (Lead, "name"), (Lead, "company")):
        for obj in model.objects.all():
            value = getattr(obj, field) or ""
            if value.endswith(" (sample)"):
                setattr(obj, field, value[: -len(" (sample)")])
                obj.save(update_fields=[field])
    Lead.objects.filter(name="Spa enquiry").update(name="Selam Tesfaye", source="PHONE", next_follow_up=day(1))
step("names", rename)

addis = Branch.objects.get(name__startswith="Addis")
hawassa = Branch.objects.get(name__startswith="Hawassa")
main = Warehouse.objects.get(is_main=True)
workers = list(Worker.objects.order_by("id"))
suppliers = list(Supplier.objects.order_by("id"))
mat = lambda start: Material.objects.get(name__istartswith=start)


def more_materials():
    rows = [("Cedar bench boards", "PIECE", "120", "50", "350", 0, "60"), ("LED sauna light", "PIECE", "14", "6", "2200", 1, "10"),
            ("Thermostat controller", "PIECE", "5", "3", "6500", 1, "4"), ("Aromatherapy dispenser", "PIECE", "2", "4", "9800", 1, "4")]
    for name, unit, stock, minimum, price, supplier, reorder in rows:
        Material.objects.get_or_create(name=name, defaults=dict(unit=unit, current_stock=D(stock), minimum_stock=D(minimum),
                                       purchase_price=D(price), supplier=suppliers[supplier], reorder_quantity=D(reorder)))
    for material in Material.objects.all():
        StockLevel.objects.get_or_create(warehouse=main, material=material, defaults={"quantity": material.current_stock})
step("materials", more_materials)

SHARE = {"DEPOSIT": D("0.50"), "CONSTRUCTION": D("0.45"), "FINAL": D("0.05")}
OFFSET = {"DEPOSIT": 0, "CONSTRUCTION": 32, "FINAL": 65}
METHODS = ["BANK", "CASH", "MOBILE"]


def pay(project, stages):
    for index, stage in enumerate(stages):
        when = min(project.order_date + timedelta(days=OFFSET[stage]), today)
        amount = (project.total_price * SHARE[stage]).quantize(D("0.01"))
        record_customer_payment(Payment(project=project, amount=amount, payment_date=when, stage=stage,
                                        method=METHODS[(index + project.pk) % 3]), user=owner)


def projects():
    specs = [
        ("Entoto View Lodge", "0911000204", "Entoto, Addis Ababa", "PRJ-S094", "STEAM", "CERAMIC", "COMPLETED", "520000", addis, 200, -120, ("DEPOSIT", "CONSTRUCTION", "FINAL")),
        ("Kazanchis Wellness Centre", "0911000205", "Kazanchis, Addis Ababa", "PRJ-S095", "SAUNA", "FINLAND_WOOD", "COMPLETED", "365000", addis, 170, -95, ("DEPOSIT", "CONSTRUCTION", "FINAL")),
        ("Lakeview Resort Hawassa", "0911000206", "Hawassa", "PRJ-S096", "STEAM", "CERAMIC", "COMPLETED", "610000", hawassa, 150, -70, ("DEPOSIT", "CONSTRUCTION", "FINAL")),
        ("Ayat Family Residence", "0911000207", "Ayat, Addis Ababa", "PRJ-S097", "SAUNA", "AUSTRALIAN_WOOD", "COMPLETED", "240000", addis, 120, -45, ("DEPOSIT", "CONSTRUCTION", "FINAL")),
        ("Bishoftu Lakeside Hotel", "0911000208", "Bishoftu", "PRJ-S098", "STEAM", "FIBERGLASS", "COMPLETED", "455000", addis, 95, -20, ("DEPOSIT", "CONSTRUCTION", "FINAL")),
        ("Summit Fitness Club", "0911000209", "Summit, Addis Ababa", "PRJ-S099", "SAUNA", "FINLAND_WOOD", "INSTALLATION", "290000", addis, 55, 6, ("DEPOSIT", "CONSTRUCTION")),
        ("Mekelle Grand Hotel", "0911000210", "Mekelle", "PRJ-S100", "STEAM", "CERAMIC", "MATERIAL", "540000", addis, 18, 50, ("DEPOSIT",)),
    ]
    for name, phone, address, number, kind, finish, status, price, branch, ago, due, stages in specs:
        customer, _ = Customer.objects.get_or_create(phone=phone, defaults={"name": name, "address": address})
        project, created = Project.objects.get_or_create(project_number=number, defaults=dict(
            customer=customer, project_type=kind, material_type=finish, status=status, total_price=D(price),
            branch=branch, order_date=day(-ago), delivery_date=day(due)))
        if created:
            pay(project, stages)
    for number, stages in (("PRJ-S101", ("DEPOSIT", "CONSTRUCTION")), ("PRJ-S102", ("DEPOSIT",)), ("PRJ-S103", ("DEPOSIT", "CONSTRUCTION"))):
        project = Project.objects.get(project_number=number)
        if not project.payments.exists():
            pay(project, stages)
step("projects and payments", projects)


def tasks():
    plans = {
        "PRJ-S101": [("Site survey and measurements", -38, -36, "DONE", 100), ("Ceramic tiling", -20, -6, "DONE", 100),
                     ("Steam generator installation", -5, 4, "IN_PROGRESS", 60), ("Glass door and finishing", 5, 12, "PLANNED", 0)],
        "PRJ-S103": [("Wood panelling", -40, -22, "DONE", 100), ("Heater and wiring", -21, -10, "DONE", 100),
                     ("Benches and finishing", -9, -2, "IN_PROGRESS", 70), ("Customer handover", -1, 2, "PLANNED", 0)],
        "PRJ-S099": [("Frame and insulation", -30, -16, "DONE", 100), ("Finland wood lining", -15, -4, "IN_PROGRESS", 85),
                     ("Heater installation", -3, 3, "BLOCKED", 20)],
        "PRJ-S100": [("Design approval", -15, -9, "DONE", 100), ("Material preparation", -8, 10, "IN_PROGRESS", 35)],
        "PRJ-S102": [("Site survey", -8, -6, "DONE", 100), ("Material preparation", 2, 14, "PLANNED", 0)],
    }
    for number, items in plans.items():
        project = Project.objects.get(project_number=number)
        if project.tasks.exists():
            continue
        for order, (name, start, end, status, progress) in enumerate(items):
            task = ProjectTask.objects.create(project=project, name=name, start_date=day(start), end_date=day(end),
                                              status=status, progress=progress, sort_order=order)
            task.workers.add(workers[order % len(workers)])
step("tasks", tasks)


def budgets():
    keys = [key for key, _ in budget_categories()]
    for number, factor in (("PRJ-S101", D("0.42")), ("PRJ-S103", D("0.08")), ("PRJ-S099", D("0.40")), ("PRJ-S100", D("0.45"))):
        project = Project.objects.get(project_number=number)
        for key in keys:
            share = factor if "MATERIAL" in key.upper() else (D("0.12") if "LABO" in key.upper() else D("0.04"))
            if number == "PRJ-S103":
                share = share / 4
            BudgetLine.objects.update_or_create(project=project, category=key,
                                                defaults={"amount": (project.total_price * share).quantize(D("1"))})
step("budgets", budgets)


def contracts():
    for index, worker in enumerate(workers):
        EmploymentContract.objects.get_or_create(worker=worker, defaults=dict(
            employment_type="PERMANENT", position=["Steam room technician", "Sauna carpenter", "Site supervisor"][index % 3],
            start_date=day(-400), monthly_salary=worker.monthly_salary))
step("contracts", contracts)


def attendance():
    sites = {0: "PRJ-S101", 1: "PRJ-S103", 2: "PRJ-S103"}
    projects_by_number = {p.project_number: p for p in Project.objects.all()}
    pattern = ["PRESENT"] * 9 + ["HALF_DAY", "PRESENT", "PRESENT", "ABSENT"]
    count = 0
    for offset in range(45, 0, -1):
        when = day(-offset)
        if when.weekday() == 6:
            continue
        for index, worker in enumerate(workers):
            status = pattern[(offset + index) % len(pattern)]
            record_attendance(worker, when, status=status, project=projects_by_number[sites[index]],
                              overtime_hours=2 if (offset + index) % 7 == 0 else 0, user=owner)
            count += 1
    print("     attendance records:", count, "labour costs:", LaborCost.objects.count())
step("attendance", attendance)


def expenses():
    rows = [("PRJ-S101", "TRANSPORT", "4500", "Transport of tiles to site", -12, "CASH", "APPROVED"),
            ("PRJ-S103", "FOOD", "2400", "Site crew lunch, installation week", -8, "CASH", "APPROVED"),
            ("PRJ-S099", "TOOLS", "7800", "Replacement drill bits and blades", -5, "MOBILE", "APPROVED"),
            ("PRJ-S101", "REPAIR", "3200", "Generator pipe fitting repair", -1, "CASH", "PENDING")]
    if ProjectExpense.objects.exists():
        return
    for number, kind, amount, text, offset, method, status in rows:
        expense = ProjectExpense.objects.create(
            project=Project.objects.get(project_number=number), expense_type=kind, amount=D(amount), description=text,
            expense_date=day(offset), payment_method=method, approval_status=status,
            approved_by=owner if status == "APPROVED" else None, approved_at=timezone.now() if status == "APPROVED" else None)
        if status == "APPROVED":
            post_project_expense(expense)
step("expenses", expenses)


def purchasing():
    s100 = Project.objects.get(project_number="PRJ-S100")
    tile, door, generator, pine = mat("Ceramic"), mat("Glass"), mat("Steam generator"), mat("Pine")
    if not Purchase.objects.exists():
        order = Purchase.objects.create(purchase_number=next_number(Purchase, "PO", field="purchase_number"), supplier=suppliers[0],
                                        purchase_date=day(-1), expected_delivery_date=day(6), notes="Tiles and glass for PRJ-S100")
        PurchaseItem.objects.create(purchase=order, material=tile, quantity=D("60"), unit_price=D("1200"))
        PurchaseItem.objects.create(purchase=order, material=door, quantity=D("2"), unit_price=D("18000"))
    if not PurchaseRequest.objects.exists():
        request = PurchaseRequest.objects.create(number=next_number(PurchaseRequest, "PR"), requested_by=owner, project=s100,
                                                 needed_by=day(10), reason="Materials for the Mekelle steam room")
        PurchaseRequestItem.objects.create(request=request, material=tile, quantity=D("40"))
        PurchaseRequestItem.objects.create(request=request, material=generator, quantity=D("1"))
    if not MaterialIssue.objects.exists():
        issue = MaterialIssue.objects.create(project=Project.objects.get(project_number="PRJ-S101"), warehouse=main,
                                             issue_date=today, issued_by=owner, notes="Tiles for the second wall")
        MaterialIssueItem.objects.create(issue=issue, material=tile, quantity=D("12"), unit_cost=tile.purchase_price)
    if not StockAdjustment.objects.exists():
        StockAdjustment.objects.create(material=pine, quantity=D("-3"), reference="Stock count", adjustment_date=today,
                                       notes="Damaged boards found during the count", created_by=owner)
step("purchasing and approvals", purchasing)


def sales():
    rows = [("Hanna Girma", "0911000402", "Skyline Apartments", "REFERRAL", "SAUNA", "CONTACTED", 2),
            ("Yonas Bekele", "0911000403", "Bole Fitness", "WEBSITE", "STEAM", "QUOTED", 5),
            ("Mahlet Abebe", "0911000404", "", "SOCIAL", "MOROCCO", "NEW", 1),
            ("Dawit Mekonnen", "0911000405", "Adama Rest House", "PHONE", "STEAM", "WON", None)]
    for name, phone, company, source, interest, status, follow in rows:
        Lead.objects.get_or_create(phone=phone, defaults=dict(name=name, company=company, source=source, interest=interest,
                                   status=status, next_follow_up=day(follow) if follow is not None else None, assigned_to=owner))
    if not Quotation.objects.exists():
        lead = Lead.objects.get(phone="0911000403")
        quotation = Quotation.objects.create(number=next_number(Quotation, "QUO"), lead=lead, quote_date=day(-4), valid_until=day(26),
                                             project_type="STEAM", material_type="CERAMIC", seats=6, proposed_delivery_date=day(60),
                                             status="SENT", created_by=owner)
        for text, material, quantity, price in (("Ceramic tile", mat("Ceramic"), "30", "1500"), ("Steam generator 6 kW", mat("Steam generator"), "1", "78000"),
                                                ("Glass door", mat("Glass"), "1", "24000"), ("Installation labour", None, "1", "95000")):
            QuotationLine.objects.create(quotation=quotation, description=text, material=material, quantity=D(quantity), unit_price=D(price))
step("leads and quotation", sales)


def people():
    if not LeaveRequest.objects.exists():
        LeaveRequest.objects.create(worker=workers[1], leave_type="ANNUAL", start_date=day(7), end_date=day(11),
                                    reason="Family event", requested_by=owner)
    last_month = (today.replace(day=1) - timedelta(days=1)).replace(day=1)
    create_payroll(last_month, user=owner)
step("leave and payroll", people)


def assets():
    rows = [("Toyota Hilux pickup", "VEHICLE", "2150000", 120, "In the yard", None), ("Tile cutter", "TOOL", "28000", 60, "Main store", workers[0]),
            ("Cordless drill set", "TOOL", "18500", 36, "On site", workers[1]), ("Office laptop", "COMPUTER", "65000", 48, "Office", None)]
    for index, (name, category, cost, life, location, holder) in enumerate(rows, start=1):
        Asset.objects.get_or_create(name=name, defaults=dict(code=f"AST-{index:04d}", category=category, cost=D(cost), useful_life_months=life,
                                    purchase_date=day(-300 + index * 30), acquisition="ALREADY_OWNED", branch=addis, location=location,
                                    holder=holder, status="IN_USE" if holder else "IN_STORE"))
step("assets", assets)

print("summary:", {m.__name__: m.objects.count() for m in (Customer, Project, Payment, ProjectTask, LaborCost, ProjectExpense, Lead, Quotation, Asset)})
