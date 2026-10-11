from django.contrib.sessions.models import Session
from django.core import mail
from django.test import TestCase

from accounts.models import Address, User
from accounts.templatetags.housemax import inr


class UserModelTests(TestCase):
    def test_email_is_normalised_and_admin_role_grants_staff(self):
        user = User.objects.create_user("  Asha@Example.COM ", "pw-12345678", first_name="Asha")
        self.assertEqual(user.email, "asha@example.com")
        self.assertFalse(user.is_staff)
        admin = User.objects.create_superuser("boss@example.com", "pw-12345678", first_name="Boss")
        self.assertTrue(admin.is_staff and admin.is_superuser)
        self.assertEqual(admin.role, User.Role.ADMIN)

    def test_only_one_default_address(self):
        user = User.objects.create_user("a@example.com", "pw-12345678")
        fields = {"name": "Home", "address": "1 Road", "city": "Pune", "state": "MH", "zip_code": "411001"}
        first = Address.objects.create(user=user, is_default=True, **fields)
        Address.objects.create(user=user, is_default=True, **fields)
        first.refresh_from_db()
        self.assertFalse(first.is_default)
        self.assertEqual(user.addresses.filter(is_default=True).count(), 1)


class AuthViewTests(TestCase):
    def test_register_logs_in_and_redirects_to_safe_next(self):
        response = self.client.post("/auth/register", {
            "first_name": "Asha", "last_name": "Rao", "email": "asha@example.com",
            "password": "Sup3r-secret-pw", "next": "/shop",
        })
        self.assertRedirects(response, "/shop", fetch_redirect_response=False)
        self.assertEqual(self.client.get("/profile").status_code, 200)

    def test_register_rejects_duplicate_email(self):
        User.objects.create_user("asha@example.com", "pw-12345678")
        response = self.client.post("/auth/register", {"first_name": "A", "email": "ASHA@example.com",
                                                      "password": "Sup3r-secret-pw"})
        self.assertEqual(response.status_code, 400)
        self.assertContains(response, "already exists", status_code=400)

    def test_login_rejects_bad_password_and_open_redirect(self):
        User.objects.create_user("asha@example.com", "Sup3r-secret-pw")
        bad = self.client.post("/auth/login", {"email": "asha@example.com", "password": "nope"})
        self.assertContains(bad, "Invalid email or password", status_code=400)
        ok = self.client.post("/auth/login", {"email": "asha@example.com", "password": "Sup3r-secret-pw",
                                              "next": "https://evil.example/"})
        self.assertRedirects(ok, "/", fetch_redirect_response=False)

    def test_logout_all_removes_every_session(self):
        User.objects.create_user("asha@example.com", "Sup3r-secret-pw")
        other = self.client_class()
        for client in (self.client, other):
            client.post("/auth/login", {"email": "asha@example.com", "password": "Sup3r-secret-pw"})
        self.assertEqual(Session.objects.count(), 2)
        self.client.post("/auth/logout-all")
        self.assertEqual(Session.objects.count(), 0)
        self.assertEqual(other.get("/profile").status_code, 302)

    def test_password_reset_round_trip(self):
        User.objects.create_user("asha@example.com", "Old-secret-pw1")
        self.client.post("/auth/forgot-password", {"email": "asha@example.com"})
        self.assertEqual(len(mail.outbox), 1)
        link = next(line for line in mail.outbox[0].body.splitlines() if "/auth/reset-password/" in line)
        path = link.split("testserver", 1)[1]
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200)
        response = self.client.post(path, {"new_password1": "New-secret-pw2", "new_password2": "New-secret-pw2"})
        self.assertRedirects(response, "/auth/login", fetch_redirect_response=False)
        self.assertTrue(self.client.login(email="asha@example.com", password="New-secret-pw2"))

    def test_profile_and_address_crud(self):
        user = User.objects.create_user("asha@example.com", "Sup3r-secret-pw", first_name="Asha")
        self.client.force_login(user)
        self.client.post("/profile", {"action": "profile", "first_name": "Asha", "last_name": "R", "phone": "999",
                                      "bio": ""})
        user.refresh_from_db()
        self.assertEqual(user.phone, "999")
        self.client.post("/profile/addresses/new", {"type": "home", "name": "Home", "address": "1 Road",
                                                    "city": "Pune", "state": "MH", "zip_code": "411001",
                                                    "country": "India"})
        address = user.addresses.get()
        self.assertTrue(address.is_default)
        other = User.objects.create_user("b@example.com", "pw-12345678")
        self.client.force_login(other)
        self.assertEqual(self.client.post(f"/profile/addresses/{address.pk}/delete").status_code, 404)

    def test_health(self):
        self.assertEqual(self.client.get("/health").json(), {"status": "ok", "database": "ok"})


class InrFilterTests(TestCase):
    def test_lakh_grouping(self):
        self.assertEqual(inr(107817), "₹1,07,817")
        self.assertEqual(inr("999.50"), "₹1,000")
        self.assertEqual(inr(12345678), "₹1,23,45,678")
        self.assertEqual(inr(0), "₹0")


class DashboardTests(TestCase):
    def test_dashboard_shows_only_own_data(self):
        from planner.models import SavedPlan

        me = User.objects.create_user("me@example.com", "pw-12345678", first_name="Me")
        other = User.objects.create_user("other@example.com", "pw-12345678")
        SavedPlan.objects.create(user=me, name="My plan", data={})
        SavedPlan.objects.create(user=other, name="Their plan", data={})
        self.assertEqual(self.client.get("/dashboard").status_code, 302)
        self.client.force_login(me)
        response = self.client.get("/dashboard")
        self.assertContains(response, "My plan")
        self.assertNotContains(response, "Their plan")
