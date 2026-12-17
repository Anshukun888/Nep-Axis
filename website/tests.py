import re
from pathlib import Path

from django.conf import settings
from django.contrib.staticfiles import finders
from django.test import TestCase

from .models import Promise


class HomePageTests(TestCase):
    def test_home_page_loads(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Nep-Axis")


class PromiseTests(TestCase):
    def test_only_switched_on_promises_show(self):
        page = self.client.get("/")
        self.assertContains(page, "A checklist for every room")
        self.assertNotContains(page, "insured")
        Promise.objects.update(active=True)
        self.assertContains(self.client.get("/"), "insured")
        Promise.objects.update(active=False)
        self.assertNotContains(self.client.get("/"), "What you can expect")


class StylesheetTests(TestCase):
    def setUp(self):
        base_html = (Path(settings.BASE_DIR) / "templates" / "base.html").read_text(encoding="utf-8")
        self.css_files = re.findall(r"""{%\s*static\s+['"]([^'"]+\.css)['"]\s*%}""", base_html)
        self.assertTrue(self.css_files, "base.html links to no CSS files")

    def test_css_files_in_base_html_can_be_found(self):
        for path in self.css_files:
            with self.subTest(path=path):
                self.assertIsNotNone(finders.find(path))

    def test_addresses_carry_a_version_so_browsers_load_changed_files(self):
        page = self.client.get("/").content.decode()
        addresses = re.findall(r'(?:href|src)="(/static/[^"]+)"', page)
        self.assertGreater(len(addresses), len(self.css_files))
        for address in addresses:
            with self.subTest(address=address):
                self.assertRegex(address, r"\?v=\d+$")

    def test_css_files_are_served_when_debug_is_off(self):
        # Django runs tests with DEBUG off, the state in which the CSS used to return 404.
        for path in self.css_files:
            with self.subTest(path=path):
                response = self.client.get(f"/static/{path}")
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.headers["Content-Type"].split(";")[0], "text/css")
                response.close()
