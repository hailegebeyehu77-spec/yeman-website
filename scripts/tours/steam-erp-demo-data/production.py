"""Fictional production activity for the throwaway demo database (video only)."""
from datetime import timedelta
from decimal import Decimal as D
from django.contrib.auth import get_user_model
from django.utils import timezone
from core.models import Branch
from customers.models import Customer
from finance.models import MoneyAccount
from inventory.models import Warehouse
from manufacturing.models import Product, ProductCategory, ProductionRun, ProductSale, ProductSaleLine, RecipeLine
from manufacturing.services import (confirm_production, new_run_number, new_sale_number, record_product_sale,
                                    refill_from_recipe, save_product)
from projects.models import Material, Worker

owner = get_user_model().objects.get(username="demo-owner")
today = timezone.localdate()
main = Warehouse.objects.get(is_main=True)
addis = Branch.objects.order_by("id").first()
worker = Worker.objects.order_by("id").first()

def step(name, fn):
    try:
        fn(); print("ok  ", name)
    except Exception as error:
        print("FAIL", name, "->", repr(error)[:400])

def tidy():
    for store in Warehouse.objects.filter(name__endswith=" (sample)"):
        store.name = store.name[:-9]; store.save(update_fields=["name"])
    for product in Product.objects.filter(name__endswith=" (sample)"):
        product.name = product.name[:-9]; save_product(product)
    for cat in ProductCategory.objects.filter(name__endswith=" (sample)"):
        cat.name = cat.name[:-9]; cat.save(update_fields=["name"])
step("names", tidy)

def bench():
    if Product.objects.filter(name="Sauna bench, 2 m").exists():
        return
    category, _ = ProductCategory.objects.get_or_create(name="Sauna furniture")
    product = save_product(Product(name="Sauna bench, 2 m", category=category, selling_price=D("18500"), default_store=main))
    RecipeLine.objects.create(product=product, material=Material.objects.get(name="Cedar bench boards"), quantity_per_unit=D("6"))
    RecipeLine.objects.create(product=product, material=Material.objects.get(name="Pine board"), quantity_per_unit=D("0.8"))
step("bench product", bench)

from manufacturing import services as ms

def store_with(material_rows):
    for store in Warehouse.objects.order_by("id"):
        if all(ms.quantity_in(material, store) >= quantity for material, quantity in material_rows):
            return store
    return None

def runs():
    plan = [("Fiberglass chair", 6, -12), ("Fiberglass chair", 8, -4), ("Sauna bench, 2 m", 5, -2)]
    for name, pieces, days in plan:
        product = Product.objects.get(name=name)
        store = store_with(product.recipe_for(pieces))
        if store is None:
            print("  no store holds the materials for", pieces, name); continue
        when = today + timedelta(days=days)
        run = ProductionRun(number=new_run_number(when), production_date=when, product=product, quantity_produced=D(pieces),
                            quantity_rejected=D(0), worker=worker, from_warehouse=store, to_warehouse=store, branch=addis,
                            created_by=owner, notes="Batch for stock")
        run.save(); refill_from_recipe(run); confirm_production(run, user=owner)
    print("  runs:", list(ProductionRun.objects.values_list("number", "status", "quantity_produced", "to_warehouse__name")))
step("production runs", runs)

def sales():
    if ProductSale.objects.exists():
        return
    cash = MoneyAccount.objects.filter(kind="CASH").first() or MoneyAccount.objects.first()
    chair, bench = Product.objects.get(name="Fiberglass chair"), Product.objects.get(name="Sauna bench, 2 m")
    store = store_with([(chair.stock_item, D("4"))])
    sale = ProductSale(number=new_sale_number(today), sale_date=today - timedelta(days=3), customer_name="Selam Hotel", branch=addis,
                       warehouse=store, settlement="CASH", money_account=cash, vat_treatment="INCLUDED", vat_rate=D("15"))
    record_product_sale(sale, [ProductSaleLine(product=chair, quantity=D("4"), unit_price=None)], user=owner)
    customer = Customer.objects.order_by("id")[1]
    store = store_with([(bench.stock_item, D("2")), (chair.stock_item, D("2"))]) or store_with([(bench.stock_item, D("2"))])
    lines = [ProductSaleLine(product=bench, quantity=D("2"), unit_price=None)]
    if ms.quantity_in(chair.stock_item, store) >= 2:
        lines.append(ProductSaleLine(product=chair, quantity=D("2"), unit_price=None))
    credit = ProductSale(number=new_sale_number(today), sale_date=today - timedelta(days=1), customer=customer, branch=addis, warehouse=store,
                         settlement="CREDIT", vat_treatment="INCLUDED", vat_rate=D("15"))
    record_product_sale(credit, lines, user=owner)
    print("  sales:", list(ProductSale.objects.values_list("number", "settlement", "total_amount")))
step("product sales", sales)
