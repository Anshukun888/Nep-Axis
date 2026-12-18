import re
from pathlib import Path

from django.conf import settings
from django.contrib.staticfiles import finders
from django.test import TestCase

from bookings.models import BusinessSettings

from .icons import ICONS
from .models import CleaningType, Promise


class HomePageTests(TestCase):
    def test_home_page_loads(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Nep-Axis")

    def test_visitors_see_no_link_to_the_staff_pages(self):
        response = self.client.get("/")
        self.assertNotContains(response, "Staff login")
        self.assertNotContains(response, "/office/")
        self.assertNotContains(response, "/admin/")


class OpeningVideoTests(TestCase):
    def test_video_comes_before_the_hero_and_its_files_exist(self):
        page = self.client.get("/").content.decode()
        self.assertLess(page.index('id="opening"'), page.index('id="hero"'))
        self.assertEqual(page.count("<h1"), 1)
        for name in ["opening.mp4", "opening-small.mp4", "opening.jpg", "opening-small.jpg"]:
            self.assertIn(f"video/{name}", page)
            self.assertTrue(finders.find(f"video/{name}"))

    def test_scrolling_plays_the_film(self):
        """The film never starts by itself: opening.js moves it with the scroll."""
        page = self.client.get("/").content.decode()
        tag = page[page.index("<video") :].split(">")[0]
        for word in ["muted", "playsinline", 'preload="auto"']:
            self.assertIn(word, tag)
        for word in ["autoplay", "loop"]:
            self.assertNotIn(word, tag)
        self.assertContains(self.client.get("/"), "Your place is next.")

    def test_the_two_parts_have_different_buttons(self):
        page = self.client.get("/").content.decode()
        parts = [page.split(f'id="{name}"')[1].split("</section>")[0] for name in ["opening", "hero"]]
        links = [set(re.findall(r'class="btn[^"]*" href="([^"]+)"', part)) for part in parts]
        self.assertTrue(links[0] and links[1])
        self.assertFalse(links[0] & links[1])

    def test_other_pages_do_not_load_it(self):
        self.assertNotContains(self.client.get("/services/"), "opening.js")


class MenuTests(TestCase):
    def test_menu_stays_on_the_home_page(self):
        """The other pages have no hero to scroll back to."""
        home = self.client.get("/").content.decode()
        other = self.client.get("/services/").content.decode()
        for section in ["services", "prices", "areas", "about", "contact"]:
            with self.subTest(section=section):
                self.assertEqual(home.count(f'id="{section}"'), 1)
                self.assertIn(f'href="#{section}"', home.split("</nav>")[0])
                self.assertIn(f'href="/#{section}"', other.split("</nav>")[0])

    def test_phone_number_is_in_the_menu_and_the_book_button_is_not(self):
        for phone in ["(02) 5550 0199", ""]:
            BusinessSettings.objects.update(phone=phone)
            before, menu = self.client.get("/").content.decode().split('id="main-menu"')
            menu, after = menu.split("</nav>", 1)
            self.assertEqual('class="tel" href="tel:+61255500199"' in menu, bool(phone))
            self.assertNotIn("Book a clean", menu)
            self.assertIn("Book a clean", after.split("</header>")[0])

    def test_home_is_marked_as_the_current_page_only_there(self):
        self.assertIn('aria-current="page">Home</a>', self.client.get("/").content.decode())
        self.assertIn('<a href="/">Home</a>', self.client.get("/services/").content.decode())

    def test_services_menu_lists_every_type_on_every_page(self):
        CleaningType.objects.filter(slug="gym-cleaning").update(active=False)
        for url in ["/", "/services/", "/contact/"]:
            menu = self.client.get(url).content.decode().split('id="all-types"')[1].split("</nav>")[0]
            with self.subTest(url=url):
                self.assertIn('href="/services/house-cleaning/"', menu)
                self.assertIn('href="/?quote=carpet-cleaning#book"', menu)
                self.assertEqual(menu.count("?quote="), 27)
                self.assertEqual(menu.count('href="/suburbs/'), 17 + 1)
                self.assertIn("Call anytime", menu)
                self.assertNotIn("Gym cleaning", menu)

    def test_menu_link_chooses_the_type_in_the_booking_form(self):
        page = self.client.get("/?quote=carpet-cleaning").content.decode()
        self.assertIn('<option value="quote-carpet-cleaning" selected', page)
        self.assertEqual(page.split('id="pick"')[1].split("</select>")[0].count(" selected"), 1)
        page = self.client.get("/?quote=<script>x").content.decode()
        self.assertNotIn(" selected", page.split('id="pick"')[1].split("</select>")[0])
        self.assertNotIn("<script>x", page)

    def test_nothing_is_chosen_in_the_calculator(self):
        page = self.client.get("/").content.decode()
        services = re.findall(r'<input[^>]*name="service"[^>]*>', page)
        self.assertEqual(len(services), 3)
        self.assertFalse([tag for tag in services if "checked" in tag])
        self.assertNotIn('name="extras"', page)


class RequiredStarTests(TestCase):
    def test_every_answer_a_customer_must_give_has_a_star(self):
        form = self.client.get("/").content.decode().split('id="bf"')[1].split("</form>")[0]
        # Type of clean, seven boxes, and the terms
        self.assertEqual(form.count('class="must"'), 9)
        self.assertRegex(form, r'Full name<b class="must" aria-hidden="true"> \*</b><input[^>]* required')


class PromiseTests(TestCase):
    def test_only_switched_on_promises_show(self):
        page = self.client.get("/")
        self.assertContains(page, "A checklist for every room")
        self.assertNotContains(page, "insured")
        Promise.objects.update(active=True)
        self.assertContains(self.client.get("/"), "insured")
        Promise.objects.update(active=False)
        self.assertNotContains(self.client.get("/"), "What you can expect")


    def test_every_card_has_its_own_icon(self):
        page = self.client.get("/")
        for name in ["dollar", "checklist", "camera", "drop", "calendar", "repeat"]:
            self.assertContains(page, ICONS[name][1], count=1)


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
