"""Core data model for the loan portfolio management tool (Phase 1).

Everything here lives in the app's own database on the bank's private server.
No model reaches out to any external service; all data enters and leaves only
through deliberate human action (forms, CSV import, CSV export).
"""

from datetime import date

from django.conf import settings
from django.core.validators import RegexValidator
from django.db import models
from django.urls import reverse

from .utils import add_months


# ---------------------------------------------------------------------------
# Borrower profile
# ---------------------------------------------------------------------------

six_digit_validator = RegexValidator(
    regex=r"^\d{6}$",
    message="Customer ID must be exactly 6 digits.",
)


class Borrower(models.Model):
    """A high-level credit view of a borrower.

    This is intentionally NOT a mirror of the bank's core system. It holds the
    handful of data points a credit officer cares about at a glance, all
    human-managed. Loans, guarantors, financials and tracked items hang off it.
    """

    ENTITY_INDIVIDUAL = "individual"
    ENTITY_BUSINESS = "business"
    ENTITY_CHOICES = [
        (ENTITY_INDIVIDUAL, "Individual"),
        (ENTITY_BUSINESS, "Business / Entity"),
    ]

    RISK_CHOICES = [(str(i), f"{i} - {label}") for i, label in [
        (1, "Minimal"),
        (2, "Modest"),
        (3, "Average"),
        (4, "Acceptable"),
        (5, "Watch"),
        (6, "Special Mention"),
        (7, "Substandard"),
        (8, "Doubtful"),
        (9, "Loss"),
    ]]

    customer_id = models.CharField(
        max_length=6,
        unique=True,
        validators=[six_digit_validator],
        help_text="6-digit customer identifier.",
    )
    name = models.CharField(max_length=255)
    entity_type = models.CharField(
        max_length=20, choices=ENTITY_CHOICES, default=ENTITY_BUSINESS
    )
    relationship_manager = models.CharField(max_length=255, blank=True)
    risk_rating = models.CharField(
        max_length=2, choices=RISK_CHOICES, blank=True
    )
    industry = models.CharField(max_length=255, blank=True)
    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["customer_id"]

    def __str__(self):
        return f"{self.customer_id} — {self.name}"

    def get_absolute_url(self):
        return reverse("borrower_detail", args=[self.pk])

    # Convenience aggregates for the high-level profile view -----------------
    @property
    def total_original_amount(self):
        return sum((loan.original_amount for loan in self.loans.all()), 0)

    @property
    def total_current_balance(self):
        return sum((loan.current_balance for loan in self.loans.all()), 0)

    @property
    def earliest_maturity(self):
        dates = [loan.maturity_date for loan in self.loans.all() if loan.maturity_date]
        return min(dates) if dates else None


# ---------------------------------------------------------------------------
# Loans
# ---------------------------------------------------------------------------

class Loan(models.Model):
    """An individual loan. A borrower profile may have several."""

    LOAN_TYPES = [
        ("term", "Term Loan"),
        ("revolver", "Revolving Line of Credit"),
        ("cre", "Commercial Real Estate"),
        ("equipment", "Equipment Finance"),
        ("sba", "SBA"),
        ("abl", "Asset-Based (Borrowing Base)"),
        ("other", "Other"),
    ]
    STATUS_CHOICES = [
        ("active", "Active"),
        ("paid", "Paid Off"),
        ("matured", "Matured"),
        ("default", "In Default"),
    ]

    borrower = models.ForeignKey(
        Borrower, on_delete=models.CASCADE, related_name="loans"
    )
    loan_number = models.CharField(max_length=50)
    loan_type = models.CharField(max_length=20, choices=LOAN_TYPES, default="term")
    original_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    current_balance = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    interest_rate = models.DecimalField(
        max_digits=6, decimal_places=3, null=True, blank=True,
        help_text="Annual rate as a percent, e.g. 7.250",
    )
    origination_date = models.DateField(null=True, blank=True)
    maturity_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="active")
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["maturity_date", "loan_number"]

    def __str__(self):
        return f"{self.loan_number} ({self.get_loan_type_display()})"


# ---------------------------------------------------------------------------
# Guarantors (shared across borrowers)
# ---------------------------------------------------------------------------

class Guarantor(models.Model):
    """A guarantor record.

    Modeled as its own entity with a many-to-many link to borrowers, because a
    single guarantor can stand behind multiple borrowers and we don't want to
    duplicate the record.
    """

    GUARANTOR_TYPES = [
        ("individual", "Individual"),
        ("entity", "Entity"),
    ]

    name = models.CharField(max_length=255)
    guarantor_type = models.CharField(
        max_length=20, choices=GUARANTOR_TYPES, default="individual"
    )
    tax_id_last4 = models.CharField(
        max_length=4, blank=True, help_text="Last 4 digits only."
    )
    guaranty_amount = models.DecimalField(
        max_digits=14, decimal_places=2, null=True, blank=True,
        help_text="Limited guaranty amount, if any. Blank = unlimited.",
    )
    borrowers = models.ManyToManyField(
        Borrower, related_name="guarantors", blank=True
    )
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


# ---------------------------------------------------------------------------
# Past financials
# ---------------------------------------------------------------------------

class FinancialStatement(models.Model):
    """Client-provided financials for a single period, tracked over time."""

    PERIOD_TYPES = [
        ("annual", "Annual (FYE)"),
        ("interim", "Interim"),
    ]

    borrower = models.ForeignKey(
        Borrower, on_delete=models.CASCADE, related_name="financials"
    )
    period_label = models.CharField(
        max_length=50, help_text="e.g. 'FY2024' or 'Q2 2025'."
    )
    period_type = models.CharField(
        max_length=20, choices=PERIOD_TYPES, default="annual"
    )
    statement_date = models.DateField(
        null=True, blank=True, help_text="Period end date."
    )

    revenue = models.DecimalField(max_digits=16, decimal_places=2, null=True, blank=True)
    ebitda = models.DecimalField(max_digits=16, decimal_places=2, null=True, blank=True)
    net_income = models.DecimalField(max_digits=16, decimal_places=2, null=True, blank=True)
    total_assets = models.DecimalField(max_digits=16, decimal_places=2, null=True, blank=True)
    total_liabilities = models.DecimalField(max_digits=16, decimal_places=2, null=True, blank=True)
    total_debt = models.DecimalField(max_digits=16, decimal_places=2, null=True, blank=True)
    cash = models.DecimalField(max_digits=16, decimal_places=2, null=True, blank=True)

    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-statement_date", "-period_label"]

    def __str__(self):
        return f"{self.borrower.customer_id} — {self.period_label}"

    @property
    def tangible_net_worth(self):
        if self.total_assets is None or self.total_liabilities is None:
            return None
        return self.total_assets - self.total_liabilities


# ---------------------------------------------------------------------------
# Tracked items: document / financial / review collection with intervals
# ---------------------------------------------------------------------------

class TrackedItem(models.Model):
    """A recurring item to collect or complete for a borrower.

    Covers documents (e.g. annual tax return), financial collections, and
    periodic reviews (e.g. annual review). Each item has its own interval and
    its own due date. Approving an item advances the due date to the next
    interval and archives the completed cycle to TrackedItemEvent.
    """

    TYPE_DOCUMENT = "document"
    TYPE_FINANCIAL = "financial"
    TYPE_REVIEW = "review"
    ITEM_TYPES = [
        (TYPE_DOCUMENT, "Document"),
        (TYPE_FINANCIAL, "Financial Statement"),
        (TYPE_REVIEW, "Review"),
    ]

    # Interval expressed in months so any cadence is possible.
    INTERVAL_CHOICES = [
        (1, "Monthly"),
        (3, "Quarterly"),
        (6, "Semi-Annual"),
        (12, "Annual"),
        (24, "Every 2 Years"),
    ]

    borrower = models.ForeignKey(
        Borrower, on_delete=models.CASCADE, related_name="tracked_items"
    )
    name = models.CharField(
        max_length=255, help_text="e.g. 'Business Tax Return' or 'Annual Review'."
    )
    item_type = models.CharField(
        max_length=20, choices=ITEM_TYPES, default=TYPE_DOCUMENT
    )
    interval_months = models.PositiveIntegerField(
        choices=INTERVAL_CHOICES, default=12
    )
    due_date = models.DateField(help_text="Next date this item is due.")

    # Current-cycle status.
    last_collected_date = models.DateField(null=True, blank=True)
    is_collected = models.BooleanField(default=False)
    is_reviewed = models.BooleanField(default=False)

    active = models.BooleanField(
        default=True, help_text="Untick to stop tracking without deleting history."
    )
    notes = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["due_date"]

    def __str__(self):
        return f"{self.name} ({self.get_interval_months_display()})"

    # Status helpers ---------------------------------------------------------
    @property
    def is_overdue(self):
        return self.active and self.due_date < date.today()

    @property
    def days_until_due(self):
        return (self.due_date - date.today()).days

    @property
    def is_due_soon(self):
        """Due within the 2-month reminder window (and not yet past due)."""
        return self.active and 0 <= self.days_until_due <= 60

    def approve(self, user=None):
        """Mark the current cycle complete and roll the due date forward.

        Records a TrackedItemEvent capturing the cycle that was just satisfied,
        then advances the due date by the interval and resets cycle status.
        """
        completed_due = self.due_date
        TrackedItemEvent.objects.create(
            tracked_item=self,
            period_due_date=completed_due,
            approved_by=user,
            collected_date=self.last_collected_date or date.today(),
        )
        self.due_date = add_months(completed_due, self.interval_months)
        self.is_collected = False
        self.is_reviewed = False
        self.last_collected_date = None
        self.save()


class TrackedItemEvent(models.Model):
    """History of a completed/approved cycle for a TrackedItem."""

    tracked_item = models.ForeignKey(
        TrackedItem, on_delete=models.CASCADE, related_name="events"
    )
    period_due_date = models.DateField(
        help_text="The due date this cycle satisfied."
    )
    collected_date = models.DateField(null=True, blank=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_items",
    )
    approved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-approved_at"]

    def __str__(self):
        return f"{self.tracked_item.name} — cycle due {self.period_due_date}"
