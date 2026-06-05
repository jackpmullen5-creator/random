"""Admin registration.

The Django admin is where an administrator creates employee logins and manages
roles. All core models are registered here too, so an admin has a full
back-office view in addition to the main app.
"""

from django.contrib import admin

from .models import (
    Borrower,
    FinancialStatement,
    Guarantor,
    Loan,
    TrackedItem,
    TrackedItemEvent,
)


class LoanInline(admin.TabularInline):
    model = Loan
    extra = 0


class FinancialStatementInline(admin.TabularInline):
    model = FinancialStatement
    extra = 0


class TrackedItemInline(admin.TabularInline):
    model = TrackedItem
    extra = 0


@admin.register(Borrower)
class BorrowerAdmin(admin.ModelAdmin):
    list_display = ("customer_id", "name", "entity_type", "risk_rating", "relationship_manager")
    search_fields = ("customer_id", "name", "relationship_manager")
    list_filter = ("entity_type", "risk_rating")
    inlines = [LoanInline, FinancialStatementInline, TrackedItemInline]


@admin.register(Loan)
class LoanAdmin(admin.ModelAdmin):
    list_display = ("loan_number", "borrower", "loan_type", "current_balance", "maturity_date", "status")
    search_fields = ("loan_number", "borrower__customer_id", "borrower__name")
    list_filter = ("loan_type", "status")


@admin.register(Guarantor)
class GuarantorAdmin(admin.ModelAdmin):
    list_display = ("name", "guarantor_type", "guaranty_amount")
    search_fields = ("name",)
    list_filter = ("guarantor_type",)
    filter_horizontal = ("borrowers",)


@admin.register(FinancialStatement)
class FinancialStatementAdmin(admin.ModelAdmin):
    list_display = ("borrower", "period_label", "period_type", "revenue", "net_income")
    search_fields = ("borrower__customer_id", "borrower__name", "period_label")
    list_filter = ("period_type",)


@admin.register(TrackedItem)
class TrackedItemAdmin(admin.ModelAdmin):
    list_display = ("name", "borrower", "item_type", "interval_months", "due_date", "is_collected", "is_reviewed", "active")
    search_fields = ("name", "borrower__customer_id", "borrower__name")
    list_filter = ("item_type", "interval_months", "active")


@admin.register(TrackedItemEvent)
class TrackedItemEventAdmin(admin.ModelAdmin):
    list_display = ("tracked_item", "period_due_date", "collected_date", "approved_by", "approved_at")
    list_filter = ("approved_at",)
