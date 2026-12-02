from django.test import TestCase
from django.urls import reverse

from accounts.models import AuditLog, User


class AccountSecurityTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("carol", password="Correct-Horse-Battery-9")
        self.admin = User.objects.create_user(
            "boss", password="Admin-Horse-Battery-9", role=User.Role.ADMIN
        )

    def login(self, username, password):
        return self.client.post(reverse("login"), {"username": username, "password": password})

    def test_password_is_hashed_with_argon2(self):
        self.assertTrue(self.user.password.startswith("argon2"))

    def test_same_error_for_wrong_password_and_unknown_user(self):
        wrong_password = self.login("carol", "wrong-password")
        unknown_user = self.login("nobody", "wrong-password")
        self.assertEqual(wrong_password.context["error"], unknown_user.context["error"])

    def test_account_locks_after_five_failures(self):
        for _ in range(5):
            self.login("carol", "wrong-password")
        self.user.refresh_from_db()
        self.assertTrue(self.user.is_locked)
        response = self.login("carol", "Correct-Horse-Battery-9")
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertEqual(response.status_code, 200)

    def test_new_user_is_employee(self):
        self.client.post(reverse("register"), {
            "username": "dave",
            "first_name": "Dave",
            "last_name": "Test",
            "email": "dave@example.com",
            "password1": "Long-Unique-Pass-77",
            "password2": "Long-Unique-Pass-77",
            "role": "ADMIN",
        })
        self.assertEqual(User.objects.get(username="dave").role, User.Role.EMPLOYEE)

    def test_short_password_rejected(self):
        self.client.post(reverse("register"), {
            "username": "erin",
            "email": "erin@example.com",
            "password1": "short1",
            "password2": "short1",
        })
        self.assertFalse(User.objects.filter(username="erin").exists())

    def test_logout_requires_post(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("logout"))
        self.assertEqual(response.status_code, 405)

    def test_employee_cannot_change_roles(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("change_role", args=[self.user.pk]), {"role": "ADMIN"})
        self.assertEqual(response.status_code, 403)
        self.user.refresh_from_db()
        self.assertEqual(self.user.role, User.Role.EMPLOYEE)

    def test_admin_cannot_set_invalid_role(self):
        self.client.force_login(self.admin)
        self.client.post(reverse("change_role", args=[self.user.pk]), {"role": "SUPERUSER"})
        self.user.refresh_from_db()
        self.assertEqual(self.user.role, User.Role.EMPLOYEE)

    def test_failed_login_is_audited(self):
        self.login("carol", "wrong-password")
        self.assertTrue(AuditLog.objects.filter(action=AuditLog.Action.LOGIN_FAILED).exists())

    def test_log_injection_is_neutralised(self):
        self.login("evil\nLOGIN_SUCCESS admin", "x")
        entry = AuditLog.objects.get(action=AuditLog.Action.LOGIN_FAILED)
        self.assertNotIn("\n", entry.detail)

    def test_security_headers_present(self):
        response = self.client.get(reverse("login"))
        self.assertIn("default-src 'self'", response["Content-Security-Policy"])
        self.assertEqual(response["X-Frame-Options"], "DENY")