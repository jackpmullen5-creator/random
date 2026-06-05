"""Views for the loan portfolio app.

All views require login. Nothing here makes an outbound network call; CSV import
and export are the only data in/out paths and both are human-initiated.
"""

import csv
import io
from datetime import date

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from .forms import (
    BorrowerForm,
    CsvImportForm,
    FinancialStatementForm,
    GuarantorForm,
    LoanForm,
    TrackedItemForm,
)
from .models import Borrower, Guarantor, TrackedItem


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------

@login_required
def dashboard(request):
    """Reminder backbone: what's overdue and what's due within 2 months."""
    today = date.today()
    active_items = (
        TrackedItem.objects.filter(active=True)
        .select_related("borrower")
    )
    overdue = [i for i in active_items if i.due_date < today]
    due_soon = [i for i in active_items if 0 <= (i.due_date - today).days <= 60]
    overdue.sort(key=lambda i: i.due_date)
    due_soon.sort(key=lambda i: i.due_date)

    context = {
        "overdue": overdue,
        "due_soon": due_soon,
        "borrower_count": Borrower.objects.count(),
        "today": today,
    }
    return render(request, "portfolio/dashboard.html", context)


# ---------------------------------------------------------------------------
# Borrowers
# ---------------------------------------------------------------------------

@login_required
def borrower_list(request):
    query = request.GET.get("q", "").strip()
    borrowers = Borrower.objects.all()
    if query:
        borrowers = borrowers.filter(
            Q(customer_id__icontains=query)
            | Q(name__icontains=query)
            | Q(relationship_manager__icontains=query)
        )
    return render(
        request,
        "portfolio/borrower_list.html",
        {"borrowers": borrowers, "query": query},
    )


@login_required
def borrower_detail(request, pk):
    borrower = get_object_or_404(Borrower, pk=pk)
    return render(
        request,
        "portfolio/borrower_detail.html",
        {
            "borrower": borrower,
            "loans": borrower.loans.all(),
            "guarantors": borrower.guarantors.all(),
            "financials": borrower.financials.all(),
            "tracked_items": borrower.tracked_items.all(),
        },
    )


@login_required
def borrower_create(request):
    form = BorrowerForm(request.POST or None)
    if form.is_valid():
        borrower = form.save()
        messages.success(request, f"Created borrower {borrower.customer_id}.")
        return redirect(borrower.get_absolute_url())
    return render(request, "portfolio/form.html", {"form": form, "title": "New Borrower"})


@login_required
def borrower_edit(request, pk):
    borrower = get_object_or_404(Borrower, pk=pk)
    form = BorrowerForm(request.POST or None, instance=borrower)
    if form.is_valid():
        form.save()
        messages.success(request, "Borrower updated.")
        return redirect(borrower.get_absolute_url())
    return render(
        request, "portfolio/form.html",
        {"form": form, "title": f"Edit {borrower.customer_id}"},
    )


# ---------------------------------------------------------------------------
# Loans / financials / tracked items (child records under a borrower)
# ---------------------------------------------------------------------------

@login_required
def loan_create(request, borrower_pk):
    borrower = get_object_or_404(Borrower, pk=borrower_pk)
    form = LoanForm(request.POST or None)
    if form.is_valid():
        loan = form.save(commit=False)
        loan.borrower = borrower
        loan.save()
        messages.success(request, "Loan added.")
        return redirect(borrower.get_absolute_url())
    return render(
        request, "portfolio/form.html",
        {"form": form, "title": f"Add Loan — {borrower.name}"},
    )


@login_required
def financial_create(request, borrower_pk):
    borrower = get_object_or_404(Borrower, pk=borrower_pk)
    form = FinancialStatementForm(request.POST or None)
    if form.is_valid():
        fs = form.save(commit=False)
        fs.borrower = borrower
        fs.save()
        messages.success(request, "Financial statement added.")
        return redirect(borrower.get_absolute_url())
    return render(
        request, "portfolio/form.html",
        {"form": form, "title": f"Add Financials — {borrower.name}"},
    )


@login_required
def tracked_item_create(request, borrower_pk):
    borrower = get_object_or_404(Borrower, pk=borrower_pk)
    form = TrackedItemForm(request.POST or None)
    if form.is_valid():
        item = form.save(commit=False)
        item.borrower = borrower
        item.save()
        messages.success(request, "Tracked item added.")
        return redirect(borrower.get_absolute_url())
    return render(
        request, "portfolio/form.html",
        {"form": form, "title": f"Add Tracked Item — {borrower.name}"},
    )


@login_required
def tracked_item_edit(request, pk):
    item = get_object_or_404(TrackedItem, pk=pk)
    form = TrackedItemForm(request.POST or None, instance=item)
    if form.is_valid():
        form.save()
        messages.success(request, "Tracked item updated.")
        return redirect(item.borrower.get_absolute_url())
    return render(
        request, "portfolio/form.html",
        {"form": form, "title": f"Edit {item.name}"},
    )


@login_required
def tracked_item_approve(request, pk):
    """Approve the current cycle and roll the due date to the next interval."""
    item = get_object_or_404(TrackedItem, pk=pk)
    if request.method == "POST":
        old_due = item.due_date
        item.approve(user=request.user)
        messages.success(
            request,
            f"Approved '{item.name}'. Due date rolled from {old_due} to {item.due_date}.",
        )
    return redirect(item.borrower.get_absolute_url())


# ---------------------------------------------------------------------------
# Guarantors
# ---------------------------------------------------------------------------

@login_required
def guarantor_list(request):
    return render(
        request, "portfolio/guarantor_list.html",
        {"guarantors": Guarantor.objects.prefetch_related("borrowers").all()},
    )


@login_required
def guarantor_create(request):
    form = GuarantorForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, "Guarantor added.")
        return redirect("guarantor_list")
    return render(request, "portfolio/form.html", {"form": form, "title": "New Guarantor"})


@login_required
def guarantor_edit(request, pk):
    guarantor = get_object_or_404(Guarantor, pk=pk)
    form = GuarantorForm(request.POST or None, instance=guarantor)
    if form.is_valid():
        form.save()
        messages.success(request, "Guarantor updated.")
        return redirect("guarantor_list")
    return render(
        request, "portfolio/form.html",
        {"form": form, "title": f"Edit {guarantor.name}"},
    )


# ---------------------------------------------------------------------------
# Export (clean CSV) — by borrower or whole database
# ---------------------------------------------------------------------------

def _loan_rows(borrowers):
    """Yield one CSV row per loan across the given borrowers."""
    header = [
        "customer_id", "borrower_name", "entity_type", "risk_rating",
        "relationship_manager", "loan_number", "loan_type",
        "original_amount", "current_balance", "interest_rate",
        "origination_date", "maturity_date", "status",
    ]
    yield header
    for b in borrowers:
        loans = list(b.loans.all())
        if not loans:
            yield [b.customer_id, b.name, b.entity_type, b.risk_rating,
                   b.relationship_manager, "", "", "", "", "", "", "", ""]
            continue
        for loan in loans:
            yield [
                b.customer_id, b.name, b.entity_type, b.risk_rating,
                b.relationship_manager, loan.loan_number, loan.loan_type,
                loan.original_amount, loan.current_balance, loan.interest_rate,
                loan.origination_date, loan.maturity_date, loan.status,
            ]


def _csv_response(filename, rows):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    writer = csv.writer(response)
    for row in rows:
        writer.writerow(row)
    return response


@login_required
def export_all(request):
    borrowers = Borrower.objects.prefetch_related("loans").all()
    stamp = date.today().isoformat()
    return _csv_response(f"portfolio_export_{stamp}.csv", _loan_rows(borrowers))


@login_required
def export_borrower(request, pk):
    borrower = get_object_or_404(Borrower, pk=pk)
    return _csv_response(
        f"borrower_{borrower.customer_id}_{date.today().isoformat()}.csv",
        _loan_rows([borrower]),
    )


# ---------------------------------------------------------------------------
# One-time borrower import
# ---------------------------------------------------------------------------

@login_required
def import_borrowers(request):
    form = CsvImportForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        raw = form.cleaned_data["csv_file"].read().decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(raw))
        created, skipped = 0, 0
        for row in reader:
            cid = (row.get("customer_id") or "").strip()
            name = (row.get("name") or "").strip()
            if not cid or not name:
                skipped += 1
                continue
            _, was_created = Borrower.objects.get_or_create(
                customer_id=cid,
                defaults={
                    "name": name,
                    "entity_type": (row.get("entity_type") or "business").strip() or "business",
                    "relationship_manager": (row.get("relationship_manager") or "").strip(),
                    "risk_rating": (row.get("risk_rating") or "").strip(),
                    "industry": (row.get("industry") or "").strip(),
                },
            )
            created += 1 if was_created else 0
            skipped += 0 if was_created else 1
        messages.success(
            request,
            f"Import complete: {created} borrower(s) created, {skipped} skipped "
            "(missing fields or already existed).",
        )
        return redirect("borrower_list")
    return render(request, "portfolio/import.html", {"form": form})
