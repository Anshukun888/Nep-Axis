"""Security fixes from the December 2026 check. Each test failed before its fix."""

import io
import os
import runpy
import shutil
import subprocess
import tempfile
import uuid
from pathlib import Path
from unittest import skipUnless
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache
from django.core.checks import run_checks
from django.core.exceptions import ImproperlyConfigured
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from bookings.forms import BookingForm
from bookings.models import Booking, EmailLog
from bookings.suburb_list import sydney_suburbs
from bookings.test_booking import BookingTestCase
from office.tests import OfficeTestCase
from website.models import JobPhoto

SETTINGS_FILE = Path(settings.BASE_DIR, "config", "settings.py")
LIVE = {
    "DEBUG": "False",
    "SECRET_KEY": "test-only-" + "k" * 50,
    "ALLOWED_HOSTS": "nepaxis.example",
    "CSRF_TRUSTED_ORIGINS": "https://nepaxis.example",
    "BEHIND_PROXY": "",
    "EMAIL_HOST_USER": "",
    "EMAIL_HOST_PASSWORD": "",
    "HSTS_SECONDS": "",
    "LIVE_SITE": "",
}


def load_settings(**env):
    """config/settings.py read again with these values in place of the .env file."""
    with patch.dict(os.environ, LIVE | env), patch("dotenv.load_dotenv"):
        return runpy.run_path(str(SETTINGS_FILE))


class HttpsSettingsTests(TestCase):
    HTTPS_ONLY = ["SECURE_SSL_REDIRECT", "SESSION_COOKIE_SECURE", "CSRF_COOKIE_SECURE"]

    def test_live_site_uses_https_only(self):
        live = load_settings()
        for name in self.HTTPS_ONLY:
            with self.subTest(name=name):
                self.assertIs(live.get(name), True)
        self.assertGreater(live.get("SECURE_HSTS_SECONDS", 0), 0)

    def test_https_stays_off_on_this_computer(self):
        local = load_settings(DEBUG="True", ALLOWED_HOSTS="127.0.0.1,localhost")
        for name in self.HTTPS_ONLY:
            with self.subTest(name=name):
                self.assertFalse(local.get(name, False))
        self.assertFalse(local.get("SECURE_HSTS_SECONDS", 0))

    def test_debug_off_on_this_computer_still_runs_on_plain_http(self):
        local = load_settings(LIVE_SITE="False", BEHIND_PROXY="True")
        for name in self.HTTPS_ONLY:
            with self.subTest(name=name):
                self.assertFalse(local.get(name, False))
        self.assertFalse(local.get("SECURE_HSTS_SECONDS", 0))
        self.assertEqual(local["EMAIL_BACKEND"], "django.core.mail.backends.console.EmailBackend")

    def test_https_header_of_the_proxy_is_trusted_only_behind_a_proxy(self):
        header = ("HTTP_X_FORWARDED_PROTO", "https")
        self.assertEqual(load_settings(BEHIND_PROXY="True").get("SECURE_PROXY_SSL_HEADER"), header)
        self.assertIsNone(load_settings().get("SECURE_PROXY_SSL_HEADER"))

    def test_deploy_check_has_no_warnings_with_live_settings(self):
        live = load_settings()
        names = [*self.HTTPS_ONLY, "SECURE_HSTS_SECONDS", "SECRET_KEY", "DEBUG", "ALLOWED_HOSTS"]
        with override_settings(**{name: live.get(name, getattr(settings, name, None)) for name in names}):
            problems = run_checks(include_deployment_checks=True, tags=["security"])
        # Left for the owner, because both are hard to undo: HSTS for every subdomain, and the browsers' preload list.
        owner_decides = {"security.W005", "security.W021"}
        self.assertEqual([problem.id for problem in problems if problem.id not in owner_decides], [])

    def test_staff_logins_end_after_12_hours(self):
        for mode in ["True", "False"]:
            with self.subTest(debug=mode):
                self.assertEqual(load_settings(DEBUG=mode).get("SESSION_COOKIE_AGE"), 12 * 60 * 60)


class SecretKeyTests(TestCase):
    def test_built_in_key_is_refused_for_a_public_address(self):
        with self.assertRaises(ImproperlyConfigured):
            load_settings(DEBUG="True", SECRET_KEY="", ALLOWED_HOSTS="nepaxis.example")

    def test_built_in_key_still_works_on_this_computer(self):
        local = load_settings(DEBUG="True", SECRET_KEY="", ALLOWED_HOSTS="127.0.0.1,localhost")
        self.assertTrue(local["SECRET_KEY"])


class EmailSetupTests(BookingTestCase):
    def test_live_site_without_gmail_does_not_print_customer_emails(self):
        backend = load_settings()["EMAIL_BACKEND"]
        with override_settings(EMAIL_BACKEND=backend), self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(self.send().status_code, 302)
        self.assertTrue(Booking.objects.exists())  # The booking is still saved.
        statuses = set(EmailLog.objects.values_list("status", flat=True))
        self.assertEqual(statuses, {EmailLog.Status.FAILED})

    def test_this_computer_still_prints_emails(self):
        local = load_settings(DEBUG="True", ALLOWED_HOSTS="127.0.0.1")
        self.assertEqual(local["EMAIL_BACKEND"], "django.core.mail.backends.console.EmailBackend")


class ContentSecurityPolicyTests(OfficeTestCase):
    def policy(self, url):
        return dict(
            part.strip().split(" ", 1)
            for part in self.client.get(url).headers.get("Content-Security-Policy", "").split(";")
            if part.strip()
        )

    def test_every_page_has_a_policy_that_allows_the_site_itself(self):
        for url in [reverse("home"), reverse("office_home"), reverse("admin:index")]:
            with self.subTest(url=url):
                policy = self.policy(url)
                self.assertEqual(policy.get("default-src"), "'self'")
                self.assertEqual(policy.get("script-src"), "'self'")  # No inline or outside scripts
                self.assertIn("https://fonts.googleapis.com", policy.get("style-src-elem", ""))
                self.assertIn("https://fonts.gstatic.com", policy.get("font-src", ""))
                self.assertEqual(policy.get("frame-ancestors"), "'none'")
                self.assertEqual(policy.get("object-src"), "'none'")


class SharedLimitTests(OfficeTestCase):
    """The counts must survive a restart, and be shared by every process of the live server."""

    @override_settings(BOOKINGS_PER_HOUR=1)
    def test_booking_limit_survives_a_restart(self):
        self.assertEqual(self.send().status_code, 302)
        cache.clear()  # What a restart or a second process sees
        self.assertEqual(self.send(slot=self.slots[1].pk).status_code, 429)

    @override_settings(WRONG_PASSWORDS_ALLOWED=2)
    def test_login_limit_survives_a_restart(self):
        self.client.logout()
        for _ in range(2):
            self.client.post(reverse("office_login"), {"username": "owner", "password": "wrong"})
        cache.clear()
        page = self.client.post(reverse("office_login"), {"username": "owner", "password": "test-only"})
        self.assertContains(page, "Too many wrong passwords")

    @override_settings(BOOKINGS_PER_HOUR=1, BEHIND_PROXY=True)
    def test_one_ipv6_network_counts_as_one_connection(self):
        def send(address, **changes):
            return self.client.post(reverse("book"), self.form_data(**changes), HTTP_X_FORWARDED_FOR=address)

        self.assertEqual(send("2001:db8::1").status_code, 302)
        self.assertEqual(send("2001:db8::2", slot=self.slots[1].pk).status_code, 429)
        self.assertEqual(send("2001:db8:0:1::1", slot=self.slots[1].pk).status_code, 302)  # Another network

    @override_settings(WRONG_PASSWORDS_ALLOWED=2, BEHIND_PROXY=True)
    def test_login_limit_covers_the_whole_ipv6_network(self):
        self.client.logout()
        for n in range(1, 3):
            self.client.post(
                reverse("office_login"), {"username": "owner", "password": "wrong"}, HTTP_X_FORWARDED_FOR=f"2001:db8::{n}"
            )
        page = self.client.post(
            reverse("office_login"), {"username": "owner", "password": "wrong"}, HTTP_X_FORWARDED_FOR="2001:db8::99"
        )
        self.assertContains(page, "Too many wrong passwords")

    def test_counts_are_not_in_the_excel_export(self):
        from office.export import tables

        self.assertNotIn("RequestCount", [model.__name__ for model in tables()])


class FormTextTests(BookingTestCase):
    def assertRefused(self, response, field):
        self.assertEqual(response.status_code, 400)
        self.assertIn(field, response.context["form"].errors)
        self.assertFalse(Booking.objects.exists())

    def test_suburb_cannot_carry_a_web_address(self):
        for text in ["Win at https://scam.example now", "scam.example", "Call me: www.scam.example", "a@scam.example"]:
            with self.subTest(text=text):
                self.assertRefused(self.send(suburb=text), "suburb")

    def test_every_sydney_suburb_and_odd_spellings_are_still_accepted(self):
        names = [*sydney_suburbs(), "St. Ives", "O'Connor", "Bligh Park-Windsor", "Saint Peters"]
        refused = [
            name for name in names if "suburb" in BookingForm(self.form_data(suburb=name)).errors
        ]
        self.assertEqual(refused, [])

    def test_name_is_one_line(self):
        self.assertRefused(self.send(name="Test\n\nOwner note: give a refund"), "name")


class FarDateTests(BookingTestCase):
    def test_far_future_date_gets_an_answer_not_an_error(self):
        response = self.client.get(reverse("availability"), {"service": "house-cleaning", "date": "9999-12-31"})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["message"])


class SameFormKeyTests(BookingTestCase):
    def test_another_person_with_the_same_form_key_gets_a_booking_of_their_own(self):
        key = str(uuid.uuid4())
        first = self.send(form_key=key)
        second = self.send(form_key=key, name="Other Person", phone="0400 222 222", email="other@example.com")
        self.assertEqual(Booking.objects.count(), 2)
        self.assertNotEqual(first.url, second.url)

    def test_the_same_person_sending_twice_still_gets_one_booking(self):
        key = str(uuid.uuid4())
        first, second = self.send(form_key=key), self.send(form_key=key)
        self.assertEqual((Booking.objects.count(), first.url), (1, second.url))


class SearchTests(OfficeTestCase):
    def test_search_words_stay_out_of_the_web_address(self):
        first = self.make(Status.CONFIRMED, phone="0400 123 456")
        self.make(Status.NEW, phone="0400 777 888", slot=1)
        response = self.client.post(reverse("office_bookings"), {"q": "0400 123 456"}, follow=True)
        self.assertEqual(set(response.context["page"].object_list), {first})
        for url, _ in response.redirect_chain:
            self.assertNotIn("123", url)

    def test_search_in_the_address_bar_is_ignored(self):
        self.make(Status.CONFIRMED, phone="0400 123 456")
        response = self.client.get(reverse("office_bookings"), {"q": "nobody"})
        self.assertEqual(len(response.context["page"].object_list), 1)

    def test_search_needs_a_login(self):
        self.client.logout()
        response = self.client.post(reverse("office_bookings"), {"q": "0400"})
        self.assertIn(reverse("office_login"), response.url)


Status = Booking.Status


class UploadTests(TestCase):
    def setUp(self):
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        media = override_settings(MEDIA_ROOT=folder)
        media.enable()
        self.addCleanup(media.disable)
        self.client.force_login(get_user_model().objects.create_superuser("owner"))

    def picture(self, kind, size=(60, 40)):
        data = io.BytesIO()
        Image.new("RGB", size, "red").save(data, kind)
        return data.getvalue()

    def send(self, name, data):
        files = {side: SimpleUploadedFile(name, data, content_type="image/jpeg") for side in ["before", "after"]}
        return self.client.post(reverse("admin:website_jobphoto_add"), {"title": "Oven", "order": 0, **files})

    def test_jpg_png_and_webp_are_accepted(self):
        for name, kind in [("a.jpg", "JPEG"), ("a.png", "PNG"), ("a.webp", "WEBP")]:
            with self.subTest(kind=kind):
                self.assertEqual(self.send(name, self.picture(kind)).status_code, 302)

    def test_other_kinds_are_refused_with_a_message(self):
        eps = b"%!PS-Adobe-3.0 EPSF-3.0\n%%BoundingBox: 0 0 10 10\n"  # Saving one needs Ghostscript
        files = [(name, self.picture(kind)) for name, kind in [("a.gif", "GIF"), ("a.bmp", "BMP"), ("a.tiff", "TIFF")]]
        files += [("a.jpg", self.picture("BMP")), ("a.eps", eps), ("a.svg", b"<svg xmlns='http://www.w3.org/2000/svg'/>")]
        for name, data in files:
            with self.subTest(name=name):
                response = self.send(name, data)
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.context["adminform"].form.errors)
        self.assertFalse(JobPhoto.objects.exists())

    def test_broken_photo_gets_a_message_not_an_error(self):
        response = self.send("cut.jpg", self.picture("JPEG", (800, 800))[:2000])
        self.assertEqual(response.status_code, 200)
        self.assertFalse(JobPhoto.objects.exists())

    def test_very_large_files_are_refused(self):
        response = self.send("big.jpg", self.picture("JPEG") + b"0" * (16 * 1024 * 1024))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(JobPhoto.objects.exists())


@skipUnless(shutil.which("git") and Path(settings.BASE_DIR, ".git").exists(), "Needs the Git folder")
class RepositoryTests(TestCase):
    def ignored(self, name):
        found = subprocess.run(["git", "check-ignore", "-q", name], cwd=settings.BASE_DIR)
        return found.returncode == 0

    def test_copies_of_secrets_and_data_are_ignored(self):
        for name in [".env", ".env.live", "db.sqlite3", "db.sqlite3-journal", "db.sqlite3.bak", "nep-axis-2026-12-18.xlsx"]:
            with self.subTest(name=name):
                self.assertTrue(self.ignored(name))
        self.assertFalse(self.ignored(".env.example"))


class RequirementsTests(TestCase):
    def test_every_package_has_a_fixed_version(self):
        lines = Path(settings.BASE_DIR, "requirements.txt").read_text().splitlines()
        loose = [line for line in lines if line.strip() and not line.startswith("#") and "==" not in line]
        self.assertEqual(loose, [])
