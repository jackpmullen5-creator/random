"""Generate a realistic sample database to build and demo against.

Usage:
    python manage.py seed_data            # add sample data
    python manage.py seed_data --flush    # wipe portfolio data first, then seed

Creates borrowers (with 6-digit IDs), loans, shared guarantors, past
financials, and tracked items with varied intervals and due dates — including
some overdue and some due-soon so the dashboard is populated. All data is
fabricated; no external source is contacted.
"""

import random
from datetime import date, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand

from portfolio.models import (
    Borrower,
    FinancialStatement,
    Guarantor,
    Loan,
    TrackedItem,
)
from portfolio.utils import add_months

COMPANIES = [
    ("Northwind Manufacturing", "Manufacturing"),
    ("Cedar Ridge Logistics", "Transportation"),
    ("Blue Harbor Seafood", "Food & Beverage"),
    ("Summit Medical Group", "Healthcare"),
    ("Ironclad Construction", "Construction"),
    ("Greenfield Agriculture", "Agriculture"),
    ("Lakeshore Hospitality", "Hospitality"),
    ("Pioneer Auto Group", "Retail"),
    ("Cascade Software", "Technology"),
    ("Meridian Real Estate", "Real Estate"),
    ("Apex Wholesale Distribution", "Wholesale"),
    ("Riverstone Brewing Co.", "Food & Beverage"),
]

RMS = ["A. Patel", "J. Romano", "S. Nguyen", "D. Brooks", "M. Carter"]

GUARANTOR_NAMES = [
    "Robert Ellison", "Maria Santos", "Holdco Partners LLC",
    "James Whitfield", "Karen Doyle",
]

TRACKED_TEMPLATES = [
    ("Business Tax Return", TrackedItem.TYPE_DOCUMENT, 12),
    ("Personal Tax Return (Guarantor)", TrackedItem.TYPE_DOCUMENT, 12),
    ("CPA-Prepared Financials", TrackedItem.TYPE_FINANCIAL, 12),
    ("Interim Financials", TrackedItem.TYPE_FINANCIAL, 3),
    ("Borrowing Base Certificate", TrackedItem.TYPE_DOCUMENT, 1),
    ("Annual Review", TrackedItem.TYPE_REVIEW, 12),
    ("Insurance Certificate", TrackedItem.TYPE_DOCUMENT, 12),
]


class Command(BaseCommand):
    help = "Seed the database with realistic sample portfolio data."

    def add_arguments(self, parser):
        parser.add_argument(
            "--flush", action="store_true",
            help="Delete existing portfolio data before seeding.",
        )

    def handle(self, *args, **options):
        random.seed(42)

        if options["flush"]:
            self.stdout.write("Flushing existing portfolio data…")
            for model in (TrackedItem, FinancialStatement, Loan, Guarantor, Borrower):
                model.objects.all().delete()

        today = date.today()
        guarantors = [
            Guarantor.objects.create(
                name=name,
                guarantor_type="entity" if "LLC" in name or "Partners" in name else "individual",
                tax_id_last4=f"{random.randint(0, 9999):04d}",
                guaranty_amount=random.choice([None, Decimal("500000.00"), Decimal("1000000.00")]),
            )
            for name in GUARANTOR_NAMES
        ]

        used_ids = set()
        for name, industry in COMPANIES:
            # Unique 6-digit customer id.
            while True:
                cid = f"{random.randint(100000, 999999)}"
                if cid not in used_ids:
                    used_ids.add(cid)
                    break

            borrower = Borrower.objects.create(
                customer_id=cid,
                name=name,
                entity_type=Borrower.ENTITY_BUSINESS,
                relationship_manager=random.choice(RMS),
                risk_rating=str(random.randint(3, 6)),
                industry=industry,
            )

            # 1–3 loans.
            for n in range(random.randint(1, 3)):
                orig = Decimal(random.randint(250, 5000) * 1000)
                bal = orig * Decimal(random.randint(40, 100)) / Decimal(100)
                orig_date = today - timedelta(days=random.randint(200, 1500))
                loan_type = random.choice(["term", "revolver", "cre", "equipment", "abl"])
                Loan.objects.create(
                    borrower=borrower,
                    loan_number=f"{cid}-{n + 1:02d}",
                    loan_type=loan_type,
                    original_amount=orig,
                    current_balance=bal.quantize(Decimal("0.01")),
                    interest_rate=Decimal(random.randint(550, 925)) / Decimal(100),
                    origination_date=orig_date,
                    maturity_date=add_months(orig_date, random.choice([36, 60, 84])),
                    status="active",
                )

            # Link 1–2 guarantors (shared across borrowers).
            for g in random.sample(guarantors, random.randint(1, 2)):
                g.borrowers.add(borrower)

            # Past financials for the last 2–3 fiscal years.
            for yrs_ago in range(random.randint(2, 3)):
                year = today.year - 1 - yrs_ago
                rev = Decimal(random.randint(2, 40) * 1000000)
                FinancialStatement.objects.create(
                    borrower=borrower,
                    period_label=f"FY{year}",
                    period_type="annual",
                    statement_date=date(year, 12, 31),
                    revenue=rev,
                    ebitda=(rev * Decimal("0.12")).quantize(Decimal("0.01")),
                    net_income=(rev * Decimal("0.06")).quantize(Decimal("0.01")),
                    total_assets=(rev * Decimal("0.8")).quantize(Decimal("0.01")),
                    total_liabilities=(rev * Decimal("0.5")).quantize(Decimal("0.01")),
                    total_debt=(rev * Decimal("0.3")).quantize(Decimal("0.01")),
                    cash=(rev * Decimal("0.05")).quantize(Decimal("0.01")),
                )

            # 3–5 tracked items with spread-out due dates: some overdue,
            # some due soon, some comfortably in the future.
            for tmpl_name, item_type, interval in random.sample(TRACKED_TEMPLATES, random.randint(3, 5)):
                offset = random.choice([-40, -10, 20, 45, 120, 200])
                TrackedItem.objects.create(
                    borrower=borrower,
                    name=tmpl_name,
                    item_type=item_type,
                    interval_months=interval,
                    due_date=today + timedelta(days=offset),
                    is_collected=offset > 30 and random.random() < 0.5,
                )

        self.stdout.write(self.style.SUCCESS(
            f"Seeded {Borrower.objects.count()} borrowers, "
            f"{Loan.objects.count()} loans, "
            f"{Guarantor.objects.count()} guarantors, "
            f"{FinancialStatement.objects.count()} financials, "
            f"{TrackedItem.objects.count()} tracked items."
        ))
