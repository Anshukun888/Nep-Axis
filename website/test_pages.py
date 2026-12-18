"""The pages of Phase 5: services, suburbs, questions, blog, photos, legal and error pages."""

import io
import re
import shutil
import tempfile
from datetime import timedelta
from pathlib import Path

from django.contrib.auth import get_user_model
from django.contrib.staticfiles import finders
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.template.loader import render_to_string
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from bookings.forms import BookingForm
from bookings.instagram import instagram_link, validate_instagram
from bookings.models import BusinessSettings, Service, Suburb
from bookings.service_map import view_box

from .models import CleaningType, JobPhoto, Post, Question, Review
from .templatetags.pages import article

PLAIN_PAGES = ["services", "prices", "suburbs", "about", "contact", "questions", "photos", "blog", "privacy", "terms"]


class PageTests(TestCase):
    def test_every_page_opens_with_its_own_title(self):
        urls = [reverse(name) for name in PLAIN_PAGES]
        urls += [row.get_absolute_url() for row in [*Service.objects.all(), *Suburb.objects.all()]]
        self.assertEqual(len(urls), 10 + 4 + 17)
        titles = set()
        for url in urls:
            with self.subTest(url=url):
                page = self.client.get(url)
                self.assertContains(page, "<h1>", count=1)
                self.assertContains(page, 'class="call"')
                self.assertContains(page, 'class="wa"')
                titles.add(page.content.decode().split("<title>")[1].split("</title>")[0])
        self.assertEqual(len(titles), len(urls))

    def test_hidden_service_has_no_page(self):
        service = Service.objects.first()
        Service.objects.update(active=False)
        self.assertEqual(self.client.get(service.get_absolute_url()).status_code, 404)

    def test_commercial_has_a_quote_button_and_no_price(self):
        BusinessSettings.objects.update(whatsapp_number="0400 000 000")
        page = self.client.get(reverse("service", args=["commercial-cleaning"]))
        self.assertContains(page, "Get a quote on WhatsApp")
        self.assertNotContains(page, "How the price works")

    def test_service_page_shows_prices_from_the_database(self):
        Service.objects.filter(slug="house-cleaning").update(base_price=77)
        page = self.client.get(reverse("service", args=["house-cleaning"]))
        self.assertContains(page, "<dd>$77</dd>")
        self.assertContains(page, "15% off")
        self.assertNotContains(self.client.get(reverse("service", args=["end-of-lease-cleaning"])), "% off")

    def test_contact_page_shows_no_address_or_map(self):
        page = self.client.get(reverse("contact"))
        self.assertContains(page, "Servicing Sydney")
        for word in ["<iframe", "maps.google", "street address"]:
            self.assertNotContains(page, word)

    def test_legal_pages_are_hidden_from_search_until_the_business_is_filled_in(self):
        for name in ["privacy", "terms"]:
            page = self.client.get(reverse(name))
            self.assertContains(page, "noindex")
            self.assertNotContains(page, "Draft")
        BusinessSettings.objects.update(legal_name="Test Cleaning Pty Ltd", abn="12 345 678 901")
        for name in ["privacy", "terms"]:
            page = self.client.get(reverse(name))
            self.assertNotContains(page, "noindex")
            self.assertContains(page, "Test Cleaning Pty Ltd (ABN 12 345 678 901)")

    def test_terms_show_the_fees_from_the_settings(self):
        BusinessSettings.objects.update(late_fee=35, no_access_fee=0)
        page = self.client.get(reverse("terms"))
        self.assertContains(page, "In the last 2 days: we may charge up to $35.")
        self.assertContains(page, "cannot get in: free.")

    def test_terms_keep_consumer_rights(self):
        page = self.client.get(reverse("terms"))
        self.assertContains(page, "guarantees under the Australian Consumer Law that cannot be excluded")
        self.assertNotContains(page, "no refund")

    def test_terms_limit_what_we_pay_for_business_cleaning_only(self):
        """A limit on a home clean would be void (Australian Consumer Law, sections 64 and 64A)."""
        damage = self.client.get(reverse("terms")).content.decode().split('id="damage"')[1].split("<h2")[0]
        home, business = damage.split("Cleaning for a home")[1].split("Cleaning for a business")
        self.assertNotIn("limited to", home)
        self.assertIn("limited to", business)
        self.assertIn("as far as the law allows", business)

    def test_contents_list_matches_the_headings(self):
        for name in ["privacy", "terms"]:
            page = self.client.get(reverse(name)).content.decode().split('class="toc"')[1].split("</section>")[0]
            links = re.findall(r'<li><a href="#([a-z]+)">', page)
            self.assertGreater(len(links), 10)
            self.assertEqual(links, re.findall(r'<h2 id="([a-z]+)">', page))

    def test_booking_form_links_to_the_terms(self):
        page = self.client.get("/").content.decode()
        self.assertIn('href="/terms/"', page.split('id="bf"')[1].split("</form>")[0])
        self.assertIn('href="/privacy/"', page.split("<footer")[1])  # The owner wants it in the footer only


class PriceGuideTests(TestCase):
    def test_prices_follow_the_admin(self):
        Service.objects.filter(slug="house-cleaning").update(
            base_price=100, price_per_bedroom=10, price_per_bathroom=20
        )
        page = self.client.get(reverse("prices"))
        # Three bedrooms and two bathrooms: 100 + 30 + 40. Weekly is 15% off, in whole dollars.
        self.assertContains(page, "<dd>$170</dd>")
        self.assertContains(page, "<td>$170</td>")
        self.assertContains(page, "<td>$144</td>")
        home = self.client.get(reverse("home"))
        self.assertContains(home, "<small>From</small>$120")
        self.assertContains(home, "<td>$170</td>")
        for url in [reverse("services"), reverse("suburb", args=["newtown"])]:
            self.assertContains(self.client.get(url), "<em>From $120</em>")

    def test_lowest_price_can_really_be_booked(self):
        fields = BookingForm().fields
        self.assertEqual((fields["bedrooms"].min_value, fields["bathrooms"].min_value), (0, 1))

    def test_commercial_shows_a_quote_and_no_price(self):
        page = self.client.get(reverse("prices"))
        self.assertContains(page, "Priced by quote")
        self.assertNotContains(page, "$0")
        self.assertNotContains(self.client.get(reverse("services")), "From $0")

    def test_works_without_services_or_discounts(self):
        Service.objects.filter(slug="house-cleaning").update(active=False)
        self.assertNotContains(self.client.get(reverse("prices")), "by how often")
        Service.objects.update(active=False)
        self.assertEqual(self.client.get(reverse("prices")).status_code, 200)


class CleaningTypeTests(TestCase):
    def test_every_type_is_on_the_home_page_with_a_photo(self):
        types = CleaningType.objects.filter(active=True)
        self.assertEqual(types.count(), 32)
        for url in [reverse("home"), reverse("services")]:
            page = self.client.get(url)
            for item in types:
                with self.subTest(url=url, name=item.name):
                    self.assertContains(page, f"<b>{item.name}</b>")
                    self.assertContains(page, item.picture)
                    self.assertTrue(item.picture)

    def test_bakery_is_in_the_top_row_and_near_the_top_of_the_prices(self):
        top = ["Home cleaning", "Commercial cleaning", "Office cleaning", "Bakery cleaning"]
        self.assertEqual([item.name for item in CleaningType.objects.filter(active=True)[:4]], top)
        for url in [reverse("home"), reverse("prices")]:
            table = self.client.get(url).content.decode().split("<tbody>")[1]
            places = [table.index(name) for name in top]
            self.assertEqual(places, sorted(places))
            self.assertLess(places[-1], table.index("End of lease cleaning"))

    def test_prices_rise_with_the_size_of_the_job(self):
        for item in CleaningType.objects.all():
            with self.subTest(name=item.name):
                self.assertGreater(item.prices[0], 0)
                self.assertEqual(sorted(set(item.prices)), item.prices)

    def test_main_services_open_their_page_and_the_others_whatsapp(self):
        page = self.client.get(reverse("services")).content.decode()
        self.assertIn("quote%20for%20Gym%20cleaning.", page)
        self.assertNotIn("quote%20for%20Home%20cleaning.", page)
        self.assertNotIn("quote%20for%20Commercial%20cleaning.", page)

    def test_work_the_owner_does_not_do_is_nowhere(self):
        for url in [reverse("home"), *(reverse(name) for name in ["services", "prices"]), "/services/commercial-cleaning/"]:
            page = self.client.get(url)
            for name in ["Roof restoration", "Industrial cleaning"]:
                self.assertNotContains(page, name)

    def test_booking_form_lists_every_type(self):
        page = self.client.get(reverse("home"))
        for value in ["house-cleaning", "end-of-lease-cleaning", "quote-gym-cleaning", "quote-commercial-cleaning"]:
            self.assertContains(page, f'<option value="{value}"', count=1)
        self.assertNotContains(page, "quote-home-cleaning")

    def test_hidden_types_and_types_of_hidden_services_disappear(self):
        CleaningType.objects.filter(slug="gym-cleaning").update(active=False)
        Service.objects.filter(slug="end-of-lease-cleaning").update(active=False)
        page = self.client.get(reverse("home"))
        for name in ["Gym cleaning", "Post-construction cleaning"]:
            self.assertNotContains(page, f"<b>{name}</b>")

    def test_service_page_lists_its_own_types(self):
        page = self.client.get(reverse("service", args=["commercial-cleaning"]))
        self.assertContains(page, "<b>Office cleaning</b>")
        self.assertNotContains(page, "<b>Pool cleaning</b>")


class InstagramTests(TestCase):
    def test_username_or_link_gives_the_same_address(self):
        for text in ["some.name", "@some.name", "https://www.instagram.com/some.name/?hl=en", "instagram.com/some.name"]:
            with self.subTest(text=text):
                validate_instagram(text)
                self.assertEqual(instagram_link(text), "https://www.instagram.com/some.name/")

    def test_wrong_text_is_refused(self):
        for text in ["two words", "https://example.com/some.name", "javascript:alert(1)", "https://instagram.com/"]:
            with self.subTest(text=text), self.assertRaises(ValidationError):
                validate_instagram(text)

    def test_footer_shows_it_only_when_filled_in(self):
        BusinessSettings.objects.update(instagram="")
        self.assertNotContains(self.client.get("/"), "instagram.com")
        BusinessSettings.objects.update(instagram="@some.name")
        self.assertContains(self.client.get("/"), "https://www.instagram.com/some.name/")


class ServiceMapTests(TestCase):
    def test_every_suburb_has_a_dot(self):
        page = self.client.get(reverse("about"))
        self.assertContains(page, ' data-name="', count=Suburb.objects.with_page().count())
        self.assertContains(page, 'data-name="Newtown" data-url="/suburbs/newtown/"')

    def test_every_dot_has_its_name(self):
        html = self.client.get(reverse("about")).content.decode()
        names = re.findall(r"<text>([^<]+)</text>", html)
        self.assertEqual(names, re.findall(r'data-name="([^"]+)"', html))
        self.assertIn("Surry Hills", names)

    def test_hidden_suburbs_and_places_outside_the_drawing_have_no_dot(self):
        Suburb.objects.filter(slug="newtown").update(active=False)
        Suburb.objects.filter(slug="marrickville").update(latitude="-37.8136", longitude="144.9631")
        Suburb.objects.filter(slug="ryde").update(longitude=None)
        page = self.client.get(reverse("about"))
        for name in ["Newtown", "Marrickville", "Ryde"]:
            self.assertNotContains(page, f'data-name="{name}"')

    def test_map_zooms_to_the_suburbs_of_today(self):
        self.assertEqual(view_box([{"x": 0, "y": 0}, {"x": 300, "y": 200}]), "-26 -26 352 252")
        before = self.client.get(reverse("about")).context["service_map"]()["view_box"]
        Suburb.objects.filter(slug="blacktown").update(active=False)
        self.assertNotEqual(self.client.get(reverse("about")).context["service_map"]()["view_box"], before)

    def test_the_real_map_holds_every_dot_and_names_its_makers(self):
        page = self.client.get(reverse("about"))
        found = page.context["service_map"]()
        for box in found["pictures"]:
            self.assertIsNotNone(finders.find(box["file"]), box["file"])
            for place in found["places"]:
                self.assertTrue(box["x"] < place["spot"]["x"] < box["x"] + box["width"], place["name"])
                self.assertTrue(box["y"] < place["spot"]["y"] < box["y"] + box["height"], place["name"])
        self.assertContains(page, "img/map/sydney")
        self.assertContains(page, "© OpenStreetMap")

    def test_home_page_has_the_map_next_to_the_suburbs_too(self):
        home = self.client.get("/").content.decode()
        self.assertEqual(home.count('class="area service-map"'), 2)
        self.assertIn("service-map", home.split('id="areas"')[1].split("</section>")[0])

    def test_no_map_without_places(self):
        Suburb.objects.update(latitude=None)
        self.assertNotContains(self.client.get(reverse("about")), 'class="area service-map"')


class SuburbTests(TestCase):
    def test_every_suburb_has_its_own_text(self):
        suburbs = Suburb.objects.all()
        self.assertEqual(suburbs.with_page().count(), suburbs.count())
        paragraphs = [part for suburb in suburbs for part in suburb.about.split("\n\n")]
        tips = [tip for suburb in suburbs for tip in suburb.tips.splitlines()]
        self.assertEqual(len(set(paragraphs)), len(paragraphs))
        self.assertEqual(len(set(tips)), len(tips))
        for suburb in suburbs:
            self.assertIn(suburb.name, suburb.about)

    def test_close_suburbs_link_both_ways(self):
        for suburb in Suburb.objects.all():
            for other in suburb.nearby.all():
                self.assertIn(suburb, other.nearby.all(), f"{other} does not link back to {suburb}")
        page = self.client.get(reverse("suburb", args=["hurstville"]))
        self.assertContains(page, reverse("suburb", args=["rockdale"]))

    def test_switched_off_suburb_disappears(self):
        suburb = Suburb.objects.get(slug="newtown")
        Suburb.objects.filter(pk=suburb.pk).update(active=False)
        self.assertEqual(self.client.get(suburb.get_absolute_url()).status_code, 404)
        for url in [reverse("suburbs"), reverse("home"), reverse("suburb", args=["surry-hills"])]:
            self.assertNotContains(self.client.get(url), suburb.get_absolute_url())

    def test_suburb_without_text_is_listed_but_has_no_page(self):
        suburb = Suburb.objects.create(name="Testville", slug="testville")
        self.assertEqual(self.client.get(suburb.get_absolute_url()).status_code, 404)
        page = self.client.get(reverse("suburbs"))
        self.assertContains(page, "Testville")
        self.assertNotContains(page, suburb.get_absolute_url())


class FormLinkTests(TestCase):
    def test_links_fill_in_the_service_and_suburb(self):
        form = self.client.get("/?service=house-cleaning&suburb=surry-hills").context["form"]
        self.assertEqual(form["service"].value(), "house-cleaning")
        self.assertEqual(form["suburb"].value(), "Surry Hills")

    def test_wrong_links_are_ignored(self):
        for query in ["service=commercial-cleaning&suburb=nowhere", "service=%00<script>&suburb=<script>"]:
            page = self.client.get(f"/?{query}")
            self.assertEqual(page.status_code, 200)
            self.assertIsNone(page.context["form"]["service"].value())
            self.assertFalse(page.context["form"]["suburb"].value())


class ReviewTests(TestCase):
    def add(self, name, rating, **values):
        return Review.objects.create(name=name, rating=rating, text=f"Words of {name}", **values)

    def test_only_real_reviews_show(self):
        self.assertFalse(Review.objects.exists())  # None may come with the code.
        self.add("Unticked", 5)
        self.add("Hidden", 5, real_customer=True, active=False)
        page = self.client.get("/")
        self.assertNotContains(page, 'id="reviews"')
        self.add("First", 5, real_customer=True)
        self.add("Second", 4, real_customer=True)
        page = self.client.get("/")
        for text in ["Words of First", "Words of Second", "4.5 out of 5 on average, from the 2 reviews"]:
            self.assertContains(page, text)
        self.assertNotContains(page, "Words of Unticked")
        self.assertNotContains(page, "Words of Hidden")
        self.assertContains(page, 'class="full"', count=9)

    def test_stars_go_from_one_to_five(self):
        for rating in [0, 6]:
            with self.assertRaises(ValidationError):
                Review(name="Test", rating=rating, text="Test").full_clean()

    def test_preview_is_not_on_the_live_site(self):
        self.assertEqual(self.client.get("/preview-reviews/").status_code, 404)


class QuestionTests(TestCase):
    def test_questions_come_from_the_database(self):
        Question.objects.create(question="Only on the page?", answer="One\n\n<b>Two</b>")
        Question.objects.create(question="On both?", answer="Yes", on_home=True)
        Question.objects.create(question="Switched off?", answer="Yes", on_home=True, active=False)
        home, page = self.client.get("/"), self.client.get(reverse("questions"))
        self.assertNotContains(home, "Only on the page?")
        self.assertContains(page, "Only on the page?")
        self.assertContains(page, "&lt;b&gt;Two")
        for response in [home, page]:
            self.assertContains(response, "On both?")
            self.assertNotContains(response, "Switched off?")


class BlogTests(TestCase):
    def add(self, slug, **values):
        return Post.objects.create(title=slug, slug=slug, summary="Short", text="Text", **values)

    def test_only_live_posts_show(self):
        draft = self.add("draft-post")
        later = self.add("later-post", published=True, date=timezone.localdate() + timedelta(days=1))
        self.assertNotContains(self.client.get("/"), reverse("blog"))
        live = self.add("live-post", published=True)
        self.assertContains(self.client.get("/"), reverse("blog"))
        page = self.client.get(reverse("blog"))
        self.assertContains(page, "live-post")
        self.assertContains(self.client.get(live.get_absolute_url()), "<h1>live-post</h1>")
        for post in [draft, later]:
            self.assertNotContains(page, post.slug)
            self.assertEqual(self.client.get(post.get_absolute_url()).status_code, 404)

    def test_only_the_owner_can_open_a_draft(self):
        draft = self.add("draft-post")
        User = get_user_model()
        self.client.force_login(User.objects.create_user("worker", is_staff=True))
        self.assertEqual(self.client.get(draft.get_absolute_url()).status_code, 404)
        self.client.force_login(User.objects.create_superuser("owner"))
        self.assertContains(self.client.get(draft.get_absolute_url()), "Only you can see this post")

    def test_text_becomes_paragraphs_and_headings(self):
        html = article("One\r\n\r\nTwo\r\n## A <b>heading\r\n<script>x</script>")
        self.assertIn("<p>One</p>", html)
        self.assertIn("<p>Two</p>", html)
        self.assertIn("<h2>A &lt;b&gt;heading</h2>", html)
        self.assertNotIn("<script>", html)


class PhotoTests(TestCase):
    def setUp(self):
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        settings = override_settings(MEDIA_ROOT=folder)
        settings.enable()
        self.addCleanup(settings.disable)
        self.folder = Path(folder)

    def upload(self, name="12 Sample Street.jpg", kind="JPEG"):
        """A wide photo that a phone marked as turned, with a location, a camera name and a comment."""
        exif = Image.Exif()
        exif[0x0112] = 6  # Turned by 90 degrees
        exif[0x010F] = "SecretCamera"
        exif.get_ifd(0x8825).update({1: "S", 2: (37.0, 49.0, 0.0), 3: "E", 4: (144.0, 57.0, 0.0)})
        data = io.BytesIO()
        Image.new("RGB", (2400, 1200), "red").save(data, kind, exif=exif, comment=b"SecretNote")
        self.assertIn(b"SecretCamera", data.getvalue())
        return SimpleUploadedFile(name, data.getvalue(), content_type="image/jpeg")

    def add(self, **values):
        return JobPhoto.objects.create(title="Test oven", before=self.upload(), after=self.upload(), **values)

    def test_hidden_data_and_file_name_are_removed(self):
        photo = self.add()
        photo.refresh_from_db()
        for file in [photo.before, photo.after]:
            data = Path(file.path).read_bytes()
            self.assertNotIn(b"Secret", data)
            self.assertNotIn(b"Sample", file.name.encode())
            with Image.open(io.BytesIO(data)) as image:
                self.assertEqual(image.format, "WEBP")
                self.assertEqual(dict(image.getexif()), {})
                self.assertFalse({"exif", "xmp", "icc_profile", "comment"} & set(image.info))
                self.assertEqual(image.size, (900, 1800))

    def test_upload_in_the_admin_is_cleaned_and_bad_files_are_refused(self):
        self.client.force_login(get_user_model().objects.create_superuser("owner"))
        url = reverse("admin:website_jobphoto_add")
        data = {"title": "Oven", "active": "on", "order": 0, "after": self.upload()}
        bad = SimpleUploadedFile("photo.jpg", b"<script>not a photo</script>")
        self.assertEqual(self.client.post(url, data | {"before": bad}).status_code, 200)
        self.assertFalse(JobPhoto.objects.exists())
        self.assertRedirects(
            self.client.post(url, data | {"before": self.upload(), "after": self.upload()}),
            reverse("admin:website_jobphoto_changelist"),
        )
        self.assertNotIn(b"Secret", Path(JobPhoto.objects.get().before.path).read_bytes())

    def test_photos_need_the_customers_permission(self):
        service = Service.objects.get(slug="house-cleaning")
        photo = self.add(service=service)
        pages = [reverse("photos"), service.get_absolute_url()]
        for url in pages:
            self.assertNotContains(self.client.get(url), "Test oven")
        JobPhoto.objects.update(customer_agreed=True)
        for url in pages:
            self.assertContains(self.client.get(url), photo.before.url)
        self.assertContains(self.client.get("/"), reverse("photos"))
        JobPhoto.objects.update(active=False)
        for url in pages:
            self.assertNotContains(self.client.get(url), "Test oven")

    def files(self):
        return [path for path in self.folder.rglob("*") if path.is_file()]

    def test_old_files_are_deleted(self):
        with self.captureOnCommitCallbacks(execute=True):
            photo = self.add()
        first, second = photo.before.name, photo.after.name
        with self.captureOnCommitCallbacks(execute=True):
            photo.title = "New title"
            photo.save()
        self.assertEqual((photo.before.name, photo.after.name), (first, second))
        with self.captureOnCommitCallbacks(execute=True):
            photo.before = self.upload()
            photo.save()
        self.assertEqual(len(self.files()), 2)
        self.assertFalse((self.folder / first).exists())
        with self.captureOnCommitCallbacks(execute=True):
            JobPhoto.objects.all().delete()
        self.assertEqual(self.files(), [])


class ErrorPageTests(TestCase):
    def test_missing_page(self):
        page = self.client.get("/no-such-page/")
        self.assertContains(page, "We cannot find that page", status_code=404)
        self.assertContains(page, 'class="call"', status_code=404)

    def test_broken_page_works_without_the_database(self):
        with self.assertNumQueries(0):
            page = render_to_string("500.html")
        self.assertIn("Something went wrong", page)


class CityTests(TestCase):
    def test_no_page_names_the_wrong_city(self):
        names = ["home", "services", "prices", "suburbs", "about", "contact", "questions", "terms", "privacy"]
        urls = [reverse(name) for name in names] + [suburb.get_absolute_url() for suburb in Suburb.objects.all()]
        for url in urls:
            page = self.client.get(url)
            self.assertContains(page, "Sydney")
            for wrong in ["Melbourne", "Victoria", "VCAT"]:
                with self.subTest(url=url, wrong=wrong):
                    self.assertNotContains(page, wrong)
