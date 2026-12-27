"""The portfolio: one record per case study.

Each case study is rendered by website/case_study.html and listed in the
Work section of the homepage, in the footer and in the sitemap. To add a
project, add a CaseStudy below, its screenshots to static/images/portfolio/
(see scripts/optimize_images.py) and, for the card on the homepage, a short
recording to static/videos/portfolio/ (see scripts/tours/README.md).
"""

from dataclasses import dataclass

# Inner markup of the 24x24 feather-style icons used on feature cards.
ICONS = {
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10Z"/><path d="m9 12 2 2 4-4"/>',
    "grid": '<path d="M4 4h16v16H4z"/><path d="M4 10h16"/><path d="M10 4v16"/>',
    "card": '<rect x="2" y="6" width="20" height="12" rx="2"/><circle cx="12" cy="12" r="2.5"/><path d="M6 12h.01M18 12h.01"/>',
    "box": '<path d="m21 8-9-5-9 5 9 5 9-5Z"/><path d="M3 8v8l9 5 9-5V8"/><path d="M12 13v8"/>',
    "check": '<path d="M9 11l3 3L22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/>',
    "chart": '<path d="M3 3v18h18"/><path d="M8 17V9"/><path d="M13 17V5"/><path d="M18 17v-6"/>',
    "document": '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/><path d="M8 13h8"/><path d="M8 17h8"/>',
    "kanban": '<rect x="3" y="3" width="5" height="18" rx="1"/><rect x="10" y="3" width="5" height="12" rx="1"/><rect x="17" y="3" width="4" height="8" rx="1"/>',
    "users": '<path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
    "ledger": '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/><path d="M9 7h7"/><path d="M9 11h7"/>',
}


@dataclass(frozen=True)
class Screen:
    """One screenshot, stored as <image>-960.webp, -1600.webp and -3200.webp.

    A screen with a ``video`` is shown as a short, silent, looping recording
    instead: static/videos/portfolio/<video>.mp4 (1728 px wide, for phones and
    small windows), <video>-hd.mp4 (3840 px wide, chosen by static/js/main.js
    on large, sharp screens) and <video>-poster.webp as its first frame.
    ``width`` and ``height`` then describe the recording and the screenshot
    stays as the fallback picture. See scripts/tours/README.md for how the
    recordings are made.
    """

    image: str
    window: str
    title: str
    text: str
    alt: str
    width: int = 1600
    height: int = 920
    video: str = ""

    @property
    def src_960(self):
        return f"images/portfolio/{self.image}-960.webp"

    @property
    def src_1600(self):
        return f"images/portfolio/{self.image}-1600.webp"

    @property
    def src_3200(self):
        return f"images/portfolio/{self.image}-3200.webp"

    @property
    def video_src(self):
        return f"videos/portfolio/{self.video}.mp4"

    @property
    def video_hd_src(self):
        return f"videos/portfolio/{self.video}-hd.mp4"

    @property
    def poster_src(self):
        return f"videos/portfolio/{self.video}-poster.webp"


@dataclass(frozen=True)
class Feature:
    icon: str
    title: str
    text: str

    @property
    def icon_svg(self):
        return ICONS[self.icon]


@dataclass(frozen=True)
class Item:
    label: str
    value: str


@dataclass(frozen=True)
class Tile:
    """A close crop of one screen, cut by scripts/crop_tiles.py.

    Shown in the highlights grid of a case study; ``slide`` is the index of
    the matching screenshot in the gallery, which opens when the tile is
    clicked.
    """

    image: str
    title: str
    text: str
    alt: str
    slide: int = 0

    @property
    def src_640(self):
        return f"images/portfolio/tiles/{self.image}-640.webp"

    @property
    def src_1280(self):
        return f"images/portfolio/tiles/{self.image}-1280.webp"


@dataclass(frozen=True)
class CaseStudy:
    slug: str
    name: str
    title_start: str
    title_accent: str
    status: str
    client_short: str
    lead: str
    page_title: str
    page_description: str
    client: str
    industry: str
    project_type: str
    technology: str
    hero: Screen
    overview_heading: tuple
    overview: str
    summary: tuple
    client_heading: tuple
    client_text: str
    contribution: str
    client_summary: tuple
    gallery_intro: str
    screens: tuple
    features: tuple
    tech: tuple
    cta_heading: str
    cta_text: str
    card_summary: str
    card_facts: tuple
    card_chips: tuple
    related: str = ""
    related_text: str = ""
    priority: float = 0.8
    highlights: tuple = ()
    highlights_heading: tuple = ("Six screens that show", "how it works.")
    highlights_intro: str = ""


ADDIS_SPA_WORKS = (
    "Addis Spa Works specialises in the design and installation of custom-built saunas for "
    "residential and commercial environments. Its services include steam-room solutions, sauna "
    "installations, after-sales support and routine maintenance."
)

ERP_SCREENS = (
    Screen(
        "erp-dashboard", "Steam ERP · Dashboard", "Owner dashboard",
        "Customers, active projects, money received and still to collect, a year of income by month, and every app the owner may open.",
        "Steam ERP owner dashboard with app tiles, key figures and a bar chart of money received by month",
    ),
    Screen(
        "erp-overview", "Steam ERP · Business overview", "Business overview",
        "The one-page health check: cash and bank, what customers owe, what the company owes, profit this month, six months of income against expenses, late tasks, stock value and the latest payroll.",
        "Business overview page with financial summary cards, an income and expenses chart and work and sales figures",
    ),
    Screen(
        "erp-board", "Steam ERP · Projects board", "Projects board",
        "Every customer job on a Kanban board by stage, from deposit received to completed. The same jobs are one click away as a list.",
        "Projects shown as cards in columns for each stage of the work",
    ),
    Screen(
        "erp-project", "Steam ERP · Project", "Project page",
        "The stage bar, price, money received, balance, cost breakdown and estimated profit of one job, with tasks, photos, payments and budget a click away.",
        "A project page with a stage bar, project information, money summary and cost cards",
    ),
    Screen(
        "erp-approvals", "Steam ERP · Approvals", "Approvals",
        "Purchases, material issues, stock adjustments and project expenses wait in four queues until the owner approves or rejects them.",
        "Approval dashboard with four queues of pending requests and review buttons",
    ),
    Screen(
        "erp-inventory", "Steam ERP · Inventory", "Inventory",
        "Stock, minimum, unit and value per material, low-stock warnings and a reorder list, with QR labels that open a material from a phone.",
        "Inventory page with totals and a table of materials, stock levels, prices and status",
    ),
    Screen(
        "erp-pnl", "Steam ERP · Profit and loss", "Profit and loss",
        "Income, project costs and net profit for any period, split by branch, straight from the double-entry ledger. Every statement downloads as Excel, CSV or PDF.",
        "Profit and loss statement with income, expenses, net profit and a breakdown by branch",
    ),
    Screen(
        "erp-payroll", "Steam ERP · Payroll", "Payroll",
        "Pay for the month worked out from attendance and contracts: income tax by bracket, pension, overtime and payslips, prepared by HR and approved by the owner.",
        "Payroll run listing workers with paid days, gross pay, income tax, pension and net pay",
    ),
    Screen(
        "erp-amharic", "Steam ERP · ዳሽቦርድ", "In Amharic",
        "The same system in Amharic with the Ethiopian calendar; each person chooses their own language and calendar.",
        "The dashboard shown in Amharic with an Ethiopian calendar date",
    ),
)

ERP_TOUR = Screen(
    "erp-dashboard", "Steam ERP · Dashboard", "A tour of Steam ERP",
    "The owner dashboard, the projects board, a project page, approvals, inventory, profit and loss and the business overview.",
    "A short recording of Steam ERP: the owner dashboard, the projects board, a project page, approvals, "
    "inventory, the profit and loss statement and the business overview",
    1280, 800, video="steam-erp-tour",
)

STEAM_ERP = CaseStudy(
    slug="steam-erp",
    name="Steam ERP",
    title_start="Steam",
    title_accent="ERP",
    status="In production",
    client_short="ADDIS IMPORT PLC",
    lead=(
        "A complete resource-planning system for ADDIS IMPORT PLC's Addis Spa Works: sales, projects, "
        "stock, purchasing, people, accounting and reports in one web application, in English and Amharic."
    ),
    page_title="Steam ERP case study | YEMAN",
    page_description=(
        "How YEMAN built Steam ERP for ADDIS IMPORT PLC: sales, projects, stock, purchasing, payroll, "
        "double-entry accounting and reports in one bilingual web application."
    ),
    client="ADDIS IMPORT PLC (Addis Spa Works)",
    industry="Steam, sauna and spa solutions",
    project_type="Enterprise resource planning (ERP) system",
    technology="Python, Django, PostgreSQL, JSON API",
    hero=ERP_TOUR,
    overview_heading=("The whole business,", "in one system."),
    overview=(
        "Steam ERP grew out of the Steam Management System that YEMAN built first for the same client. "
        "As the company grew, the system grew with it: quotations and invoices with VAT, stock in several "
        "stores with moving-average costing, purchasing with three-way matching, attendance and payroll, "
        "a double-entry ledger with financial statements, and a business overview that brings it all "
        "together. Invoices and VAT reports are prepared inside the system for the company's own records. "
        "Six roles each see only their own work, and the owner approves what matters."
    ),
    summary=(
        Item("Project type", "Enterprise resource planning system"),
        Item("Development status", "In production, extended module by module"),
        Item("Languages", "English and Amharic, Ethiopian or Gregorian calendar"),
    ),
    client_heading=("ADDIS IMPORT PLC", "· Addis Spa Works"),
    client_text=ADDIS_SPA_WORKS,
    contribution=(
        "YEMAN designed and built Steam ERP end to end: the data model and double-entry ledger, the "
        "role-based interface in English and Amharic, the phone-friendly layout, the JSON API and the "
        "staff user manual, and continues to extend it."
    ),
    client_summary=(
        Item("Business industry", "Steam, sauna and spa solutions"),
        Item("Business services", "Sauna design, installation and maintenance"),
        Item("YEMAN's contribution", "Full ERP design, development and ongoing support"),
    ),
    gallery_intro=(
        "The main screens of the system, signed in as the owner. They show Demo Steam Works PLC, a "
        "fictional company with invented customers and figures, not the client's records."
    ),
    screens=ERP_SCREENS,
    features=(
        Feature(
            "shield", "Six roles, one approval flow",
            "Owner, office, warehouse, accountant, sales and HR each see only their own work. Staff request "
            "purchases, material issues, stock adjustments, expenses, leave and payroll; the owner approves, "
            "and an audit log keeps every change.",
        ),
        Feature(
            "document", "Sales to customer sign-off",
            "Leads, quotations and invoices with VAT, customer payments, receipts and statements. The customer "
            "signs off the finished job on site, which releases the final invoice.",
        ),
        Feature(
            "kanban", "Projects on a stage bar",
            "Each job moves from deposit to completion on a stage bar, with a task schedule and timeline, "
            "budget against actual cost, site photos from phones and a Kanban board.",
        ),
        Feature(
            "box", "Stock and purchasing",
            "Several stores with transfers, moving-average costs posted to the ledger, reorder suggestions and "
            "QR labels. Purchase requests, supplier quotes, deliveries and bills are matched three ways.",
        ),
        Feature(
            "users", "People and payroll",
            "Employee records, daily attendance, leave and payroll with income-tax brackets, pension and "
            "overtime, prepared by HR and approved by the owner.",
        ),
        Feature(
            "ledger", "Accounting and reports",
            "Payments, purchases and salaries post to a double-entry ledger automatically. Profit and loss by "
            "branch, balance sheet, cash flow, VAT and withholding reports, closed periods, and every report "
            "as Excel, CSV or PDF.",
        ),
    ),
    tech=("Python", "Django", "PostgreSQL", "JSON API", "HTML", "CSS", "JavaScript"),
    cta_heading="Need an ERP shaped around your business?",
    cta_text=(
        "Steam ERP is private to the client's staff. This page describes the system without exposing the "
        "production application or its data. We are happy to walk you through it and talk about what a "
        "system for your business would include."
    ),
    card_summary=(
        "A complete ERP for a steam bath and sauna builder: sales, projects, stock, purchasing, payroll, "
        "accounting and reports in one bilingual web application."
    ),
    card_facts=(
        Item("The build", "A full resource-planning system in English and Amharic."),
        Item("Key areas", "Sales, projects, stock, purchasing, people, accounting and reports."),
    ),
    card_chips=("Python", "Django", "PostgreSQL", "Six roles", "Amharic"),
    related="steam-management-system",
    related_text=(
        "Steam ERP grew out of the Steam Management System, the first system YEMAN built for the same client."
    ),
    priority=0.9,
    highlights=(
        Tile("hl-erp-dashboard", "Owner dashboard", "Customers, projects, money received and still to collect, with every app one click away.",
             "Steam ERP owner dashboard with key figures and app tiles", 0),
        Tile("hl-erp-board", "Projects board", "Every job by stage, from deposit received to completed.",
             "Projects board with cards in columns for each stage", 2),
        Tile("hl-erp-approvals", "Approvals", "Purchases, material issues, stock adjustments and expenses wait for the owner.",
             "Approval dashboard with queues of pending requests", 4),
        Tile("hl-erp-inventory", "Inventory", "Stock, minimums, value and low-stock warnings per material.",
             "Inventory page with totals and a table of materials", 5),
        Tile("hl-erp-pnl", "Profit and loss", "Income, costs and net profit for any period, straight from the ledger.",
             "Profit and loss statement with income, expenses and net profit", 6),
        Tile("hl-erp-payroll", "Payroll", "Pay worked out from attendance and contracts, with tax and pension.",
             "Payroll run listing workers with gross pay, tax, pension and net pay", 7),
    ),
    highlights_heading=("Six screens that show", "how it works."),
    highlights_intro=(
        "Close-ups from the system, cut from the same fictional demonstration company. Open one to see "
        "the full screen in the gallery below."
    ),
)

SMS_SCREENS = (
    Screen(
        "steam-dashboard", "Steam MS · Dashboard", "Dashboard",
        "Overview of business activity: projects, payments and stock at a glance.",
        "Dashboard with summary cards for projects, payments and stock",
    ),
    Screen(
        "steam-customers", "Steam MS · Customers", "Customer management",
        "Customer records with contact details and addresses in one list.",
        "Customer list with name, phone number, email and address columns",
    ),
    Screen(
        "steam-interface-1", "Steam MS · Projects", "Projects",
        "Every project with its type, order and delivery dates, status and total price.",
        "Projects table with project number, customer, type, order and delivery dates, status and total price",
    ),
    Screen(
        "steam-interface-2", "Steam MS · Project details", "Project details",
        "Price, payments received, remaining balance, material and labour costs and the estimated profit of each project.",
        "Project details page with price, payments received, remaining balance, costs, materials used, labour and payments",
    ),
    Screen(
        "steam-interface-3", "Steam MS · Payments", "Payments",
        "All customer payments by stage: deposit, construction and final payments, with totals.",
        "Payments page with totals by stage and a table of customer payments",
    ),
    Screen(
        "steam-interface-4", "Steam MS · Approvals", "Approvals",
        "The owner's approval queue for purchases, material issues, stock adjustments and project expenses.",
        "Approval dashboard listing pending purchases, material issues, stock adjustments and project expenses",
    ),
)

STEAM_MANAGEMENT_SYSTEM = CaseStudy(
    slug="steam-management-system",
    name="Steam Management System",
    title_start="Steam Management",
    title_accent="System",
    status="Completed project",
    client_short="ADDIS IMPORT PLC",
    lead=(
        "A private business management system developed for ADDIS IMPORT PLC to organise projects, "
        "customers, payments, inventory and approvals, with access shaped by each person's role."
    ),
    page_title="Steam Management System case study | YEMAN",
    page_description=(
        "How YEMAN built a private business management system for ADDIS IMPORT PLC: projects, customers, "
        "payments, inventory and role-based access in one web application."
    ),
    client="ADDIS IMPORT PLC (Addis Spa Works)",
    industry="Steam, sauna and spa solutions",
    project_type="Private business management system",
    technology="Python, Django, PostgreSQL",
    hero=Screen(
        "steam-dashboard", "Steam MS · Dashboard", "A tour of the Steam Management System",
        "The dashboard, the project list, a project page, payments, inventory, the approval queue and customers.",
        "A short recording of the Steam Management System: the dashboard, the project list, a project page, "
        "payments, inventory, the approval queue and the customer list",
        1280, 800, video="steam-management-system-tour",
    ),
    overview_heading=("A practical solution for", "day-to-day management."),
    overview=(
        "YEMAN developed this web-based system for the company's internal operations. Each employee sees "
        "the parts of the business they are responsible for, and management gets one clear picture of "
        "projects, money and stock."
    ),
    summary=(
        Item("Project type", "Private business management system"),
        Item("Development status", "Completed and delivered to the client"),
        Item("Access", "Restricted to authorised company users"),
    ),
    client_heading=("ADDIS IMPORT PLC", "· Addis Spa Works"),
    client_text=ADDIS_SPA_WORKS,
    contribution=(
        "YEMAN designed, developed and delivered the private management system that supports the "
        "company's internal operations, from the first customer record to the final payment."
    ),
    client_summary=(
        Item("Business industry", "Steam, sauna and spa solutions"),
        Item("Business services", "Sauna design, installation and maintenance"),
        Item("YEMAN's contribution", "Custom business management system development"),
    ),
    gallery_intro=(
        "The main screens of the application, filled with fictional sample data: the customers, projects "
        "and figures are invented."
    ),
    screens=SMS_SCREENS,
    features=(
        Feature(
            "shield", "Role-based access",
            "Three user roles, Owner, Office and Warehouse, each seeing only the screens and actions their "
            "responsibilities require.",
        ),
        Feature(
            "grid", "Projects and customers",
            "Project records with type, dates, status and price, linked to a central list of customer details.",
        ),
        Feature(
            "card", "Payments and balances",
            "Deposit, construction and final payments tracked per project, with remaining balances and "
            "estimated profit.",
        ),
        Feature(
            "box", "Inventory and purchasing",
            "Materials, stock levels, stock transactions and adjustments, purchases and suppliers in one "
            "connected flow.",
        ),
        Feature(
            "check", "Approvals",
            "Purchases, material issues, stock adjustments and project expenses wait for the owner's approval "
            "before they count.",
        ),
        Feature(
            "chart", "Reports and dashboard",
            "Management views and reports that help the owner review business performance without chasing "
            "spreadsheets.",
        ),
    ),
    tech=("Python", "Django", "PostgreSQL", "HTML", "CSS", "JavaScript"),
    cta_heading="Need a system like this for your company?",
    cta_text=(
        "The live application is private and intended for authorised users of the client company. This page "
        "describes the project without giving public access to the production system or its confidential "
        "data. We are happy to walk you through it."
    ),
    card_summary=(
        "A private management platform that organises projects, customers, payments, inventory and "
        "approvals in one place, with access shaped by each person's role."
    ),
    card_facts=(
        Item("The build", "A custom web-based business management system."),
        Item("Key areas", "Projects, customers, payments, purchasing and role-based access."),
    ),
    card_chips=("Python", "Django", "PostgreSQL", "Role-based access"),
    related="steam-erp",
    related_text=(
        "The Steam Management System later grew into Steam ERP, a complete resource-planning system for "
        "the same client."
    ),
    highlights=(
        Tile("hl-sms-dashboard", "Dashboard", "Projects, payments and stock at a glance.",
             "Dashboard with summary cards for projects, payments and stock", 0),
        Tile("hl-sms-customers", "Customers", "Contact details and addresses in one list.",
             "Customer list with name, phone, email and address columns", 1),
        Tile("hl-sms-projects", "Projects", "Type, order and delivery dates, status and price per project.",
             "Projects table with dates, status and total price", 2),
        Tile("hl-sms-project", "Project details", "Price, payments, balance, costs and estimated profit.",
             "Project details page with payments, costs and profit", 3),
        Tile("hl-sms-payments", "Payments", "Deposit, construction and final payments with totals.",
             "Payments page with totals by stage and a table of payments", 4),
        Tile("hl-sms-approvals", "Approvals", "The owner's queue for purchases, issues, adjustments and expenses.",
             "Approval dashboard listing pending requests", 5),
    ),
    highlights_heading=("Six screens that show", "the daily work."),
    highlights_intro=(
        "Close-ups from the application, filled with fictional sample data. Open one to see the full "
        "screen in the gallery below."
    ),
)

# Display order: the featured project first.
CASE_STUDIES = {case.slug: case for case in (STEAM_ERP, STEAM_MANAGEMENT_SYSTEM)}
