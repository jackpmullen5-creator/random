"""Tests for core Phase 1 behavior."""

from datetime import date

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Borrower, Guarantor, TrackedItem
from .utils import add_months


class AddMonthsTests(TestCase):
    def test_simple_advance(self):
        self.assertEqual(add_months(date(2025, 1, 15), 12), date(2026, 1, 15))

    def test_quarter(self):
        self.assertEqual(add_months(date(2025, 1, 31), 3), date(2025, 4, 30))

    def test_month_end_clamp(self):
        # Jan 31 + 1 month should clamp to end of February.
        self.assertEqual(add_months(date(2025, 1, 31), 1), date(2025, 2, 28))


class TrackedItemApproveTests(TestCase):
    def setUp(self):
        self.borrower = Borrower.objects.create(customer_id="123456", name="Acme Co")

    def test_approve_rolls_due_date_and_records_event(self):
        item = TrackedItem.objects.create(
            borrower=self.borrower,
            name="Business Tax Return",
            item_type=TrackedItem.TYPE_DOCUMENT,
            interval_months=12,
            due_date=date(2025, 6, 1),
            is_collected=True,
        )
        item.approve()
        item.refresh_from_db()
        self.assertEqual(item.due_date, date(2026, 6, 1))
        self.assertFalse(item.is_collected)
        self.assertEqual(item.events.count(), 1)
        self.assertEqual(item.events.first().period_due_date, date(2025, 6, 1))


class GuarantorSharingTests(TestCase):
    def test_guarantor_can_link_multiple_borrowers(self):
        b1 = Borrower.objects.create(customer_id="111111", name="One")
        b2 = Borrower.objects.create(customer_id="222222", name="Two")
        g = Guarantor.objects.create(name="Shared Guarantor")
        g.borrowers.add(b1, b2)
        self.assertEqual(g.borrowers.count(), 2)
        self.assertIn(g, b1.guarantors.all())
        self.assertIn(g, b2.guarantors.all())


class AccessControlTests(TestCase):
    def test_dashboard_requires_login(self):
        resp = self.client.get(reverse("dashboard"))
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/login/", resp["Location"])

    def test_logged_in_user_sees_dashboard(self):
        User.objects.create_user("teller", password="pw-test-123")
        self.client.login(username="teller", password="pw-test-123")
        resp = self.client.get(reverse("dashboard"))
        self.assertEqual(resp.status_code, 200)


class ExportTests(TestCase):
    def setUp(self):
        User.objects.create_user("rm", password="pw-test-123")
        self.client.login(username="rm", password="pw-test-123")
        self.borrower = Borrower.objects.create(customer_id="654321", name="Export Co")

    def test_export_all_returns_csv(self):
        resp = self.client.get(reverse("export_all"))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp["Content-Type"], "text/csv")
        self.assertIn("654321", resp.content.decode())
