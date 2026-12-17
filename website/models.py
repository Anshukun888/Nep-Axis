from django.contrib.staticfiles import finders
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone

from bookings.models import Service, price_field
from bookings.pricing import work_out_price

from .icons import ICON_CHOICES, ICONS
from .photos import PhotoField

PHOTO_HELP = "JPG, PNG or WebP. Location and other hidden data are removed when you save."


class Promise(models.Model):
    """A card in "What you can expect". Only switch on what is true for the business."""

    title = models.CharField(max_length=80)
    text = models.TextField(max_length=300)
    points = models.TextField(blank=True, help_text="Short points, one on each line.")
    icon = models.CharField(max_length=20, choices=ICON_CHOICES, default="star")
    active = models.BooleanField(
        default=False, help_text="Show it on the website. Only tick this when it is true and you can prove it."
    )
    order = models.PositiveSmallIntegerField(default=0, help_text="Lower numbers come first.")

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "promise to customers"
        verbose_name_plural = "promises to customers"

    def __str__(self):
        return self.title

    @property
    def icon_path(self):
        return ICONS.get(self.icon, ICONS["star"])[1]


class ReviewQuerySet(models.QuerySet):
    def live(self):
        return self.filter(real_customer=True, active=True)


class Review(models.Model):
    """What a customer wrote. Made-up reviews are against Australian Consumer Law."""

    name = models.CharField(max_length=60, help_text="A first name is enough.")
    rating = models.PositiveSmallIntegerField(
        "stars", validators=[MinValueValidator(1), MaxValueValidator(5)], help_text="1 to 5, as the customer gave it."
    )
    text = models.TextField("review", max_length=600, help_text="The customer's own words.")
    about = models.CharField(max_length=80, blank=True, help_text="For example: House cleaning, Richmond")
    real_customer = models.BooleanField(
        "a real customer wrote this and agreed to show it",
        default=False,
        help_text="The review stays off the website until you tick this. Keep the message they sent you, as proof.",
    )
    active = models.BooleanField(default=True, help_text="Untick to hide the review without deleting it.")
    order = models.PositiveSmallIntegerField(default=0, help_text="Lower numbers come first.")

    objects = ReviewQuerySet.as_manager()

    class Meta:
        ordering = ["order", "-id"]
        verbose_name = "customer review"

    def __str__(self):
        return f"{self.name}, {self.rating} stars"

    @property
    def stars(self):
        """Five values, True for a filled star."""
        return [number <= self.rating for number in range(1, 6)]


class Question(models.Model):
    question = models.CharField(max_length=150)
    answer = models.TextField(help_text="Leave an empty line to start a new paragraph.")
    on_home = models.BooleanField(
        "show on the home page", default=False, help_text="Every active question is on the Questions page."
    )
    active = models.BooleanField(default=True)
    order = models.PositiveSmallIntegerField(default=0, help_text="Lower numbers come first.")

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return self.question


class CleaningType(models.Model):
    """One card in "Browse by type of clean". Each type belongs to one of the main services."""

    # Bedrooms and bathrooms behind the small, average and large price of a service in the calculator.
    ROOMS = [(0, 1), (3, 2), (5, 3)]

    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=80, unique=True)
    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name="types", help_text="Part of this service.")
    description = models.CharField(max_length=160)
    from_calculator = models.BooleanField(
        "this is the main service",
        default=False,
        help_text="The prices then come from the calculator, so they always match. The three prices below are not used.",
    )
    small_price = price_field(default=0)
    average_price = price_field(default=0)
    large_price = price_field(default=0)
    time = models.CharField("usual time", max_length=40, blank=True, help_text="For example: 2-4 hours")
    photo = PhotoField(upload_to="types/", blank=True, help_text=f"Your own photo, in place of the example. {PHOTO_HELP}")
    active = models.BooleanField(default=True)
    order = models.PositiveSmallIntegerField(default=0, help_text="Lower numbers come first.")

    class Meta:
        ordering = ["order", "name"]
        verbose_name = "type of cleaning"
        verbose_name_plural = "types of cleaning"

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        """The page of a main service, or the booking form with this type chosen, ready for a quote."""
        if self.from_calculator:
            return self.service.get_absolute_url()
        return f"{reverse('home')}?quote={self.slug}#book"

    @property
    def bookable(self):
        return self.from_calculator and self.service.has_online_price

    @property
    def prices(self):
        if self.bookable:
            return [work_out_price(self.service, *rooms)[1] for rooms in self.ROOMS]
        return [self.small_price, self.average_price, self.large_price]

    @property
    def picture(self):
        """The owner's photo, or the example photo with the same name as the slug, or nothing."""
        if self.photo:
            return self.photo.url
        path = f"img/types/{self.slug}.webp"
        return static(path) if finders.find(path) else ""


class PostQuerySet(models.QuerySet):
    def live(self):
        return self.filter(published=True, date__lte=timezone.localdate())


class Post(models.Model):
    """A blog post."""

    title = models.CharField(max_length=120)
    slug = models.SlugField(max_length=120, unique=True, help_text="The end of the web address. It cannot change later.")
    summary = models.CharField(max_length=200, help_text="One or two sentences for the blog list and for Google.")
    text = models.TextField(help_text="Leave an empty line to start a new paragraph. Start a line with ## for a heading.")
    photo = PhotoField(upload_to="blog/", blank=True, help_text=PHOTO_HELP)
    photo_description = models.CharField(
        max_length=150, blank=True, help_text="Say what the photo shows, for people who cannot see it."
    )
    published = models.BooleanField(default=False, help_text="Until you tick this, only you can open the post.")
    date = models.DateField(default=timezone.localdate, help_text="With a later date, the post waits until that day.")

    objects = PostQuerySet.as_manager()

    class Meta:
        ordering = ["-date", "-id"]
        verbose_name = "blog post"

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("post", args=[self.slug])

    @property
    def is_live(self):
        return self.published and self.date <= timezone.localdate()


class JobPhotoQuerySet(models.QuerySet):
    def live(self):
        return self.filter(customer_agreed=True, active=True)


class JobPhoto(models.Model):
    """A before and after pair from a real job."""

    title = models.CharField(
        max_length=80, help_text="For example: Oven in a two bedroom unit. Never write a name or an address."
    )
    service = models.ForeignKey(Service, on_delete=models.SET_NULL, null=True, blank=True, related_name="photos")
    before = PhotoField(upload_to="jobs/", help_text=PHOTO_HELP)
    after = PhotoField(upload_to="jobs/", help_text=PHOTO_HELP)
    customer_agreed = models.BooleanField(
        "the customer agreed to show this",
        default=False,
        help_text="The photos stay off the website until you tick this. "
        "Check that they show no faces, letters, family photos or house numbers.",
    )
    active = models.BooleanField(default=True, help_text="Untick to hide the photos without deleting them.")
    order = models.PositiveSmallIntegerField(default=0, help_text="Lower numbers come first.")

    objects = JobPhotoQuerySet.as_manager()

    class Meta:
        ordering = ["order", "-id"]
        verbose_name = "before and after photo"

    def __str__(self):
        return self.title
