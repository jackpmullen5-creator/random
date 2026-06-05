"""Forms for the main (non-admin) app views."""

from django import forms

from .models import (
    Borrower,
    FinancialStatement,
    Guarantor,
    Loan,
    TrackedItem,
)


class BorrowerForm(forms.ModelForm):
    class Meta:
        model = Borrower
        fields = [
            "customer_id", "name", "entity_type", "relationship_manager",
            "risk_rating", "industry", "notes",
        ]
        widgets = {"notes": forms.Textarea(attrs={"rows": 3})}


class LoanForm(forms.ModelForm):
    class Meta:
        model = Loan
        fields = [
            "loan_number", "loan_type", "original_amount", "current_balance",
            "interest_rate", "origination_date", "maturity_date", "status", "notes",
        ]
        widgets = {
            "origination_date": forms.DateInput(attrs={"type": "date"}),
            "maturity_date": forms.DateInput(attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 2}),
        }


class GuarantorForm(forms.ModelForm):
    class Meta:
        model = Guarantor
        fields = [
            "name", "guarantor_type", "tax_id_last4", "guaranty_amount",
            "borrowers", "notes",
        ]
        widgets = {
            "borrowers": forms.SelectMultiple(attrs={"size": 6}),
            "notes": forms.Textarea(attrs={"rows": 2}),
        }


class FinancialStatementForm(forms.ModelForm):
    class Meta:
        model = FinancialStatement
        fields = [
            "period_label", "period_type", "statement_date",
            "revenue", "ebitda", "net_income", "total_assets",
            "total_liabilities", "total_debt", "cash", "notes",
        ]
        widgets = {
            "statement_date": forms.DateInput(attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 2}),
        }


class TrackedItemForm(forms.ModelForm):
    class Meta:
        model = TrackedItem
        fields = [
            "name", "item_type", "interval_months", "due_date",
            "is_collected", "is_reviewed", "last_collected_date", "active", "notes",
        ]
        widgets = {
            "due_date": forms.DateInput(attrs={"type": "date"}),
            "last_collected_date": forms.DateInput(attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 2}),
        }


class CsvImportForm(forms.Form):
    """One-time borrower seed import.

    Expected columns: customer_id, name, entity_type, relationship_manager,
    risk_rating, industry. Only customer_id and name are required.
    """

    csv_file = forms.FileField(label="Borrower CSV file")
