"""URL routes for the portfolio app."""

from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),

    # Borrowers
    path("borrowers/", views.borrower_list, name="borrower_list"),
    path("borrowers/new/", views.borrower_create, name="borrower_create"),
    path("borrowers/<int:pk>/", views.borrower_detail, name="borrower_detail"),
    path("borrowers/<int:pk>/edit/", views.borrower_edit, name="borrower_edit"),
    path("borrowers/<int:pk>/export/", views.export_borrower, name="export_borrower"),

    # Child records
    path("borrowers/<int:borrower_pk>/loans/new/", views.loan_create, name="loan_create"),
    path("borrowers/<int:borrower_pk>/financials/new/", views.financial_create, name="financial_create"),
    path("borrowers/<int:borrower_pk>/items/new/", views.tracked_item_create, name="tracked_item_create"),
    path("items/<int:pk>/edit/", views.tracked_item_edit, name="tracked_item_edit"),
    path("items/<int:pk>/approve/", views.tracked_item_approve, name="tracked_item_approve"),

    # Guarantors
    path("guarantors/", views.guarantor_list, name="guarantor_list"),
    path("guarantors/new/", views.guarantor_create, name="guarantor_create"),
    path("guarantors/<int:pk>/edit/", views.guarantor_edit, name="guarantor_edit"),

    # Data in/out
    path("export/", views.export_all, name="export_all"),
    path("import/", views.import_borrowers, name="import_borrowers"),
]
