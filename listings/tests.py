from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.test import Client, TestCase
from django.urls import reverse
from .admin import BookingAdmin
from django.contrib import admin
from .models import Booking, Locality, PG

User = get_user_model()


class MyBookingsTests(TestCase):
    def setUp(self):
        self.tenant = User.objects.create_user(username="tenant_test", password="test-pass-123")
        self.locality = Locality.objects.create(name="Maninagar", city="Ahmedabad")
        self.pg = PG.objects.create(name="Test PG", locality=self.locality, monthly_rent=7000, gender_type="Any", available_beds=3)
        self.paid = Booking.objects.create(tenant=self.tenant, pg=self.pg, token_amount=1000, status="paid")
        self.pending = Booking.objects.create(tenant=self.tenant, pg=self.pg, token_amount=1000, status="pending")

    def test_login_required(self):
        response = self.client.get(reverse("my_bookings"))
        self.assertEqual(response.status_code, 302)

    def test_shows_paid_and_pending_bookings_newest_first(self):
        self.client.login(username="tenant_test", password="test-pass-123")
        response = self.client.get(reverse("my_bookings"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Test PG")
        self.assertContains(response, "Maninagar")
        self.assertContains(response, "Paid")
        self.assertContains(response, "Pending")
        self.assertEqual(list(response.context["bookings"]), [self.pending, self.paid])

    def test_booking_admin_configuration(self):
        model_admin = admin.site._registry[Booking]
        self.assertEqual(model_admin.list_display, ("tenant", "pg", "token_amount", "status", "created_at"))
        self.assertEqual(model_admin.list_filter, ("status",))
        self.assertEqual(model_admin.search_fields, ("tenant__username", "pg__name"))


class OwnerAccessTests(TestCase):
    def setUp(self):
        self.tenant = User.objects.create_user(username="tenant_test", password="test-pass-123")
        self.owner = User.objects.create_user(username="owner_test", password="test-pass-123")
        owner_group = Group.objects.create(name="Owner")
        perms = Permission.objects.filter(content_type__app_label="listings", codename__in=["add_pg", "change_pg", "delete_pg", "view_pg", "add_locality", "change_locality", "view_locality"])
        owner_group.permissions.set(perms)
        self.owner.groups.add(owner_group)

    def test_anonymous_redirected_from_add_pg(self):
        response = self.client.get(reverse("add_pg"))
        self.assertEqual(response.status_code, 302)

    def test_tenant_cannot_open_add_pg(self):
        self.client.login(username="tenant_test", password="test-pass-123")
        response = self.client.get(reverse("add_pg"))
        self.assertEqual(response.status_code, 403)

    def test_owner_can_open_add_pg(self):
        self.client.login(username="owner_test", password="test-pass-123")
        response = self.client.get(reverse("add_pg"))
        self.assertEqual(response.status_code, 200)


class EndToEndFlowTests(TestCase):
    """Signup -> login -> browse -> book -> pay (demo) -> My bookings, plus owner management."""

    PASSWORD = "Str0ngPass!9"

    def signup(self, client, username, role):
        return client.post(reverse("signup"), {
            "username": username, "email": f"{username}@example.com",
            "password1": self.PASSWORD, "password2": self.PASSWORD, "role": role,
        })

    def setUp(self):
        from django.core.management import call_command
        call_command("seed_demo", verbosity=0)

    def test_seed_demo_creates_five_pgs_with_photos(self):
        self.assertEqual(PG.objects.count(), 5)
        self.assertTrue(all(pg.photo for pg in PG.objects.all()))

    def test_public_pages_render(self):
        for name in ["home", "pg_list", "search", "nearby", "stats", "visit_request", "login", "signup", "forgot_password"]:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)
        self.assertEqual(self.client.get(reverse("pg_detail", args=[PG.objects.first().pk])).status_code, 200)

    def test_login_by_email_and_next_redirect(self):
        self.signup(self.client, "ten1", "Tenant")
        pg = PG.objects.first()
        target = reverse("my_bookings")
        resp = self.client.post(reverse("login") + f"?next={target}", {"username": "ten1@example.com", "password": self.PASSWORD, "next": target})
        self.assertRedirects(resp, target, fetch_redirect_response=False)
        # open-redirect attempt falls back to home
        self.client.logout()
        resp = self.client.post(reverse("login"), {"username": "ten1", "password": self.PASSWORD, "next": "https://evil.example/"})
        self.assertRedirects(resp, reverse("home"), fetch_redirect_response=False)

    def test_tenant_booking_and_demo_payment_reduces_beds(self):
        self.signup(self.client, "ten1", "Tenant")
        self.client.login(username="ten1", password=self.PASSWORD)
        pg = PG.objects.get(name="Dream PG")
        beds = pg.available_beds
        resp = self.client.post(reverse("book_pg", args=[pg.pk]))
        booking = Booking.objects.get(tenant__username="ten1")
        self.assertRedirects(resp, reverse("booking_detail", args=[booking.pk]))
        with self.settings(DEBUG=True, RAZORPAY_KEY_ID="", RAZORPAY_KEY_SECRET=""):
            self.assertContains(self.client.get(reverse("booking_detail", args=[booking.pk])), "demo payment")
            self.client.post(reverse("demo_payment", args=[booking.pk]))
        booking.refresh_from_db(); pg.refresh_from_db()
        self.assertEqual(booking.status, "paid")
        self.assertEqual(pg.available_beds, beds - 1)
        self.assertContains(self.client.get(reverse("my_bookings")), "Dream PG")

    def test_demo_payment_disabled_when_not_debug_or_keys_set(self):
        self.signup(self.client, "ten1", "Tenant")
        self.client.login(username="ten1", password=self.PASSWORD)
        booking = Booking.objects.create(tenant=User.objects.get(username="ten1"), pg=PG.objects.first())
        with self.settings(DEBUG=False):
            self.assertEqual(self.client.post(reverse("demo_payment", args=[booking.pk])).status_code, 403)
        with self.settings(DEBUG=True, RAZORPAY_KEY_ID="k", RAZORPAY_KEY_SECRET="s"):
            self.assertEqual(self.client.post(reverse("demo_payment", args=[booking.pk])).status_code, 403)

    def test_cannot_view_other_tenants_booking(self):
        self.signup(self.client, "ten1", "Tenant"); self.signup(self.client, "ten2", "Tenant")
        booking = Booking.objects.create(tenant=User.objects.get(username="ten1"), pg=PG.objects.first())
        self.client.login(username="ten2", password=self.PASSWORD)
        self.assertEqual(self.client.get(reverse("booking_detail", args=[booking.pk])).status_code, 404)

    def test_owner_manages_only_own_pg(self):
        self.signup(self.client, "own1", "Owner"); self.signup(Client(), "own2", "Owner")
        self.client.login(username="own1", password=self.PASSWORD)
        loc = Locality.objects.first()
        resp = self.client.post(reverse("add_pg"), {"name": "Mine", "locality": loc.pk, "monthly_rent": 5000, "gender_type": "Any", "available_beds": 2})
        self.assertEqual(resp.status_code, 302)
        mine = PG.objects.get(name="Mine"); self.assertEqual(mine.owner.username, "own1")
        self.assertEqual(self.client.get(reverse("edit_pg", args=[mine.pk])).status_code, 200)
        # demo (ownerless) PG and other owners' PGs are off limits
        demo = PG.objects.get(name="Dream PG")
        self.assertEqual(self.client.get(reverse("edit_pg", args=[demo.pk])).status_code, 403)
        self.assertEqual(self.client.get(reverse("delete_pg", args=[demo.pk])).status_code, 403)
        resp = self.client.post(reverse("update_beds", args=[mine.pk]), data='{"available_beds": 7}', content_type="application/json")
        self.assertEqual(resp.json()["available_beds"], 7)
        resp = self.client.post(reverse("update_beds", args=[demo.pk]), data='{"available_beds": 7}', content_type="application/json")
        self.assertEqual(resp.status_code, 403)

    def test_otp_password_reset_flow(self):
        from django.core import mail
        self.signup(self.client, "ten1", "Tenant")
        self.client.post(reverse("forgot_password"), {"email": "ten1@example.com"})
        otp = self.client.session["reset_otp"]
        self.assertIn(otp, mail.outbox[0].body)
        self.client.post(reverse("verify_otp"), {"otp": otp})
        resp = self.client.post(reverse("reset_password"), {"new_password1": "An0therPass!7", "new_password2": "An0therPass!7"})
        self.assertRedirects(resp, reverse("login"))
        self.assertTrue(Client().login(username="ten1", password="An0therPass!7"))

    def test_visit_request_logs_and_emails(self):
        from django.core import mail
        import tempfile, pathlib
        with tempfile.TemporaryDirectory() as tmp, self.settings(BASE_DIR=pathlib.Path(tmp)):
            resp = self.client.post(reverse("visit_request"), {"visitor_name": "Asha", "email": "a@example.com", "phone": "9876543210", "visit_date": "2099-01-01", "people_count": 2})
            self.assertEqual(resp.status_code, 302)
            self.assertIn("Asha", (pathlib.Path(tmp) / "visit_requests.txt").read_text())
        self.assertEqual(len(mail.outbox), 1)
