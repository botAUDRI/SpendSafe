import datetime

from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from expenses.models import Expense


class ExpenseSecurityTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user("alice", password="pass-for-tests-1")
        self.bob = User.objects.create_user("bob", password="pass-for-tests-2")
        self.manager = User.objects.create_user(
            "manager", password="pass-for-tests-3", role=User.Role.MANAGER
        )
        self.expense = Expense.objects.create(
            owner=self.alice,
            title="Taxi",
            category=Expense.Category.TRAVEL,
            amount="12.50",
            expense_date=datetime.date.today(),
        )

    def test_login_required(self):
        response = self.client.get(reverse("expense_list"))
        self.assertEqual(response.status_code, 302)

    def test_other_user_cannot_view_expense(self):
        self.client.force_login(self.bob)
        response = self.client.get(reverse("expense_detail", args=[self.expense.pk]))
        self.assertEqual(response.status_code, 404)

    def test_other_user_cannot_delete_expense(self):
        self.client.force_login(self.bob)
        self.client.post(reverse("expense_delete", args=[self.expense.pk]))
        self.assertTrue(Expense.objects.filter(pk=self.expense.pk).exists())

    def test_user_cannot_set_status_or_owner(self):
        self.client.force_login(self.alice)
        self.client.post(reverse("expense_create"), {
            "title": "Lunch",
            "category": "MEALS",
            "amount": "20.00",
            "expense_date": datetime.date.today().isoformat(),
            "status": "APPROVED",
            "owner": self.bob.pk,
        })
        expense = Expense.objects.get(title="Lunch")
        self.assertEqual(expense.status, Expense.Status.PENDING)
        self.assertEqual(expense.owner, self.alice)

    def test_future_date_rejected(self):
        self.client.force_login(self.alice)
        future = datetime.date.today() + datetime.timedelta(days=5)
        self.client.post(reverse("expense_create"), {
            "title": "Future",
            "category": "MEALS",
            "amount": "20.00",
            "expense_date": future.isoformat(),
        })
        self.assertFalse(Expense.objects.filter(title="Future").exists())

    def test_script_in_title_is_escaped(self):
        self.expense.title = "<script>alert(1)</script>"
        self.expense.save()
        self.client.force_login(self.alice)
        response = self.client.get(reverse("expense_list"))
        self.assertNotContains(response, "<script>alert(1)</script>")
        self.assertContains(response, "&lt;script&gt;")

    def test_employee_cannot_open_review_queue(self):
        self.client.force_login(self.bob)
        response = self.client.get(reverse("review_queue"))
        self.assertEqual(response.status_code, 403)

    def test_manager_can_approve(self):
        self.client.force_login(self.manager)
        self.client.post(reverse("review_expense", args=[self.expense.pk]), {"decision": "approve"})
        self.expense.refresh_from_db()
        self.assertEqual(self.expense.status, Expense.Status.APPROVED)
        self.assertEqual(self.expense.reviewed_by, self.manager)

    def test_manager_cannot_approve_own_expense(self):
        own = Expense.objects.create(
            owner=self.manager,
            title="Own",
            category=Expense.Category.OTHER,
            amount="5.00",
            expense_date=datetime.date.today(),
        )
        self.client.force_login(self.manager)
        self.client.post(reverse("review_expense", args=[own.pk]), {"decision": "approve"})
        own.refresh_from_db()
        self.assertEqual(own.status, Expense.Status.PENDING)

    def test_approve_requires_post(self):
        self.client.force_login(self.manager)
        response = self.client.get(reverse("review_expense", args=[self.expense.pk]))
        self.assertEqual(response.status_code, 405)

    def test_approved_expense_cannot_be_edited(self):
        self.expense.status = Expense.Status.APPROVED
        self.expense.save()
        self.client.force_login(self.alice)
        self.client.post(reverse("expense_update", args=[self.expense.pk]), {
            "title": "Changed",
            "category": "TRAVEL",
            "amount": "999.00",
            "expense_date": datetime.date.today().isoformat(),
        })
        self.expense.refresh_from_db()
        self.assertEqual(self.expense.title, "Taxi")