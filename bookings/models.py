import uuid

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models, transaction
from django.db.models import Exists, F, OuterRef, Q
from django.urls import reverse

from .instagram import instagram_link, validate_instagram
from .phones import call_link, normalise_phone, validate_phone, whatsapp_link
from .service_map import spot

# House cleaning has its own rules: repeat discounts and automatic confirmation.
HOUSE_CLEANING_SLUG = "house-cleaning"


def price_field(*args, **kwargs):
    return models.DecimalField(*args, max_digits=8, decimal_places=2, validators=[MinValueValidator(0)], **kwargs)


class Service(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    best_for = models.CharField(
        max_length=150, blank=True, help_text='One sentence for the guide "Which clean do I need?"'
    )
    usual_time = models.CharField(max_length=40, blank=True, help_text="For example: 2 to 4 hours.")
    about = models.TextField(blank=True, help_text="The text on the service's own page.")
    includes = models.TextField("what is included", blank=True, help_text="One point on each line.")
    good_to_know = models.TextField(blank=True, help_text="One point on each line.")
    base_price = price_field(default=0)
    price_per_bedroom = price_field(default=0)
    price_per_bathroom = price_field(default=0)
    slots_needed = models.PositiveSmallIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
        help_text="How many arrival windows this job usually takes. Customers cannot start it too late in the day, "
        "and the office gets a warning when two jobs may overlap.",
    )
    can_auto_confirm = models.BooleanField(
        default=False,
        help_text="House cleaning only. The auto-confirm switch in Business settings must be on too.",
    )
    has_online_price = models.BooleanField(default=True, help_text="Untick for jobs quoted through WhatsApp.")
    active = models.BooleanField(default=True)
    order = models.PositiveSmallIntegerField(default=0, help_text="Lower numbers come first.")

    class Meta:
        ordering = ["order", "name"]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("service", args=[self.slug])

    @property
    def from_price(self):
        """The lowest price a customer can book: a studio with one bathroom and no extras."""
        if self.has_online_price:
            return self.base_price + self.price_per_bathroom

    def clean(self):
        if self.can_auto_confirm and self.slug != HOUSE_CLEANING_SLUG:
            raise ValidationError({"can_auto_confirm": "Only house cleaning can confirm by itself."})


class Extra(models.Model):
    name = models.CharField(max_length=100, unique=True)
    price = price_field()
    per_bedroom = models.BooleanField("charged per bedroom", default=False)
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.name


class Frequency(models.Model):
    """How often a house clean repeats."""

    name = models.CharField(max_length=50, unique=True)
    discount_percent = models.DecimalField(
        max_digits=5, decimal_places=2, default=0, validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ["id"]
        verbose_name_plural = "frequencies"

    def __str__(self):
        return self.name


class SuburbQuerySet(models.QuerySet):
    def with_page(self):
        """Suburbs with their own page. Without its own text a page would only repeat the others."""
        return self.filter(active=True).exclude(about="")


class Suburb(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True)
    active = models.BooleanField(default=True)
    postcode = models.CharField(max_length=4, blank=True)
    council = models.CharField(max_length=80, blank=True)
    about = models.TextField(
        blank=True,
        help_text="The text on the suburb's own page. Write something that is true for this suburb only. "
        "The page is hidden while this is empty.",
    )
    tips = models.TextField(blank=True, help_text="Tips for booking a clean here. One on each line.")
    nearby = models.ManyToManyField("self", blank=True, help_text="Other suburbs close to this one.")
    latitude = models.DecimalField(
        max_digits=7,
        decimal_places=4,
        null=True,
        blank=True,
        help_text="For the dot on the map in the footer, such as -33.8980. "
        "Right-click the suburb in Google Maps to see both numbers. Use the middle of the suburb, not an address.",
    )
    longitude = models.DecimalField(max_digits=7, decimal_places=4, null=True, blank=True, help_text="Such as 151.1790.")

    objects = SuburbQuerySet.as_manager()

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("suburb", args=[self.slug])

    def map_spot(self):
        return spot(self.latitude, self.longitude)


def format_time(value):
    """7:00 becomes "7 am" and 13:30 becomes "1:30 pm"."""
    minutes = f":{value.minute:02d}" if value.minute else ""
    return f"{value.hour % 12 or 12}{minutes} {'am' if value.hour < 12 else 'pm'}"


class TimeSlot(models.Model):
    start_time = models.TimeField()
    end_time = models.TimeField()
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ["start_time"]
        constraints = [
            models.UniqueConstraint(fields=["start_time", "end_time"], name="unique_time_slot"),
            models.CheckConstraint(
                condition=Q(end_time__gt=F("start_time")),
                name="time_slot_ends_after_start",
                violation_error_message="The end time must be after the start time.",
            ),
        ]

    def __str__(self):
        return f"{format_time(self.start_time)} to {format_time(self.end_time)}"


class DayOff(models.Model):
    date = models.DateField(unique=True)
    reason = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["date"]
        verbose_name_plural = "days off"

    def __str__(self):
        return f"{self.date:%d %b %Y}"


class BusinessSettings(models.Model):
    """One row only. Read it with BusinessSettings.load()."""

    teams = models.PositiveSmallIntegerField(
        default=1, validators=[MinValueValidator(1)], help_text="How many jobs can start in the same arrival window. "
        "1 means a time is closed after one confirmed booking."
    )
    auto_confirm = models.BooleanField(
        "auto-confirm house cleaning",
        default=False,
        help_text="When off, every booking waits for you to confirm it.",
    )
    booking_days_ahead = models.PositiveSmallIntegerField(
        default=90,
        validators=[MinValueValidator(1), MaxValueValidator(365)],
        help_text="How many days ahead customers can book on the website.",
    )
    phone = models.CharField(max_length=30, blank=True, validators=[validate_phone])
    whatsapp_number = models.CharField(max_length=30, blank=True, validators=[validate_phone])
    email = models.EmailField(blank=True)
    instagram = models.CharField(
        max_length=100,
        blank=True,
        validators=[validate_instagram],
        help_text="Your Instagram username or the link to your page. The footer shows it once it is filled in.",
    )
    alert_email = models.EmailField(
        "private alert email",
        blank=True,
        help_text="New bookings and reminders go here. Never shown on the website. "
        "When empty, they go to the Gmail account that sends the emails.",
    )
    last_reminder_on = models.DateField(null=True, blank=True, editable=False)
    legal_name = models.CharField(
        max_length=120, blank=True, help_text="The name your ABN is registered to. Shown in the terms and the privacy policy."
    )
    abn = models.CharField(
        "ABN", max_length=20, blank=True, help_text="Shown in the terms and the privacy policy. Search engines skip both pages without it."
    )
    # A fee must match what a late change really costs the business. Unfair fees are void, with penalties.
    late_fee = price_field(
        "late cancellation fee", default=50, help_text="The most you charge inside the last 2 days. 0 means no fee."
    )
    no_access_fee = price_field(
        "same-day cancellation or no access fee",
        default=80,
        help_text="The most you charge when the customer cancels on the day or the team cannot get in. 0 means no fee.",
    )
    hours = models.TextField("opening hours", blank=True)

    class Meta:
        verbose_name = "business settings"
        verbose_name_plural = "business settings"

    def __str__(self):
        return "Business settings"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        return cls.objects.get_or_create(pk=1)[0]

    @classmethod
    def lock(cls):
        """Make other bookings wait until this transaction ends. Use it inside transaction.atomic().

        PostgreSQL locks this row. SQLite locks the whole file when the transaction starts (see settings.py).
        """
        cls.load()
        return cls.objects.select_for_update().get(pk=1)

    def call_url(self):
        return call_link(self.phone)

    def instagram_url(self):
        return instagram_link(self.instagram)

    def whatsapp_url(self, message):
        return whatsapp_link(self.whatsapp_number, message)


class Customer(models.Model):
    name = models.CharField(max_length=150)
    phone = models.CharField(max_length=30, validators=[validate_phone])
    # Not unique: people in one home can share a phone or an email.
    phone_normalised = models.CharField("normalised phone", max_length=40, editable=False, db_index=True)
    email = models.EmailField(blank=True, db_index=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        self.phone_normalised = normalise_phone(self.phone)
        self.email = self.email.strip().lower()
        super().save(*args, **kwargs)

    def call_url(self):
        return call_link(self.phone)


class BookingQuerySet(models.QuerySet):
    def with_returning(self):
        """Adds booking.returning: True when the customer booked before. For staff only."""
        earlier = Booking.objects.filter(customer=OuterRef("customer"), pk__lt=OuterRef("pk"))
        return self.annotate(returning=Exists(earlier))


class Booking(models.Model):
    class Status(models.TextChoices):
        NEW = "new", "New"
        CONFIRMED = "confirmed", "Confirmed"
        DECLINED = "declined", "Declined"
        CANCELLED = "cancelled", "Cancelled"
        DONE = "done", "Done"

    class CustomerSays(models.TextChoices):
        NEW = "new", "I am a new customer"
        RETURNING = "returning", "I have booked before"

    # Only these close a time. A new booking is a request, so others can still ask for the same time.
    HOLDS_PLACE = [Status.CONFIRMED, Status.DONE]
    FREES_PLACE = [Status.DECLINED, Status.CANCELLED]

    objects = BookingQuerySet.as_manager()

    # Filled in by save(), because it is built from the row's id.
    number = models.CharField(max_length=20, unique=True, null=True, editable=False)
    # For the customer's private page. Booking numbers are easy to guess, this is not.
    token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="bookings")
    contact_email = models.EmailField(
        blank=True, help_text="Emails about this booking go here. Leave empty to use the customer's email."
    )
    customer_says = models.CharField(
        max_length=10,
        choices=CustomerSays,
        blank=True,
        help_text="The answer on the booking form. The office works out the customer type from the phone and email.",
    )
    accepted_terms = models.DateField(
        "accepted the terms of",
        null=True,
        blank=True,
        editable=False,
        help_text="The date on the terms the customer accepted on the booking form. Empty for bookings made by staff.",
    )
    service = models.ForeignKey(Service, on_delete=models.PROTECT, related_name="bookings")
    bedrooms = models.PositiveSmallIntegerField(default=0)
    bathrooms = models.PositiveSmallIntegerField(default=0)
    extras = models.ManyToManyField(Extra, through="BookingExtra", blank=True, related_name="bookings")
    frequency = models.ForeignKey(
        Frequency,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="bookings",
        help_text="House cleaning only.",
    )
    suburb = models.CharField(max_length=100)
    street_address = models.CharField(
        max_length=200, blank=True, help_text="Staff only. Ask for it after the booking is confirmed."
    )
    date = models.DateField()
    slot = models.ForeignKey(
        TimeSlot, on_delete=models.PROTECT, related_name="bookings", verbose_name="arrival window"
    )
    # A copy of the prices on the day of booking: [{"label": "Oven", "amount": "65.00"}, ...]
    price_breakdown = models.JSONField(default=list, blank=True)
    total = price_field(null=True, blank=True, help_text="Leave empty to work it out. Commercial jobs stay empty until you quote.")
    status = models.CharField(max_length=10, choices=Status, default=Status.NEW, db_index=True)
    staff_notes = models.TextField(blank=True)
    created_at = models.DateTimeField("created", auto_now_add=True)
    updated_at = models.DateTimeField("updated", auto_now=True)

    class Meta:
        ordering = ["-date", "slot__start_time", "-id"]
        indexes = [models.Index(fields=["date", "slot"], name="booking_date_slot")]

    def __str__(self):
        return self.number or "New booking"

    def customer_whatsapp_url(self):
        return whatsapp_link(self.customer.phone, f"Hi, this is Nep-Axis about your booking {self.number}.")

    def get_absolute_url(self):
        return reverse("booking_done", args=[self.token])

    def clean(self):
        if self.frequency_id and self.service_id and self.service.slug != HOUSE_CLEANING_SLUG:
            raise ValidationError({"frequency": "Only house cleaning can repeat with a discount."})

    def save(self, *args, **kwargs):
        with transaction.atomic():
            super().save(*args, **kwargs)
            if not self.number:
                self.number = f"NA-{1000 + self.pk}"
                Booking.objects.filter(pk=self.pk).update(number=self.number)


class BookingExtra(models.Model):
    """Links a booking to an extra. An extra that is in use cannot be deleted."""

    booking = models.ForeignKey(Booking, on_delete=models.CASCADE)
    extra = models.ForeignKey(Extra, on_delete=models.PROTECT)

    class Meta:
        verbose_name = "extra"
        constraints = [models.UniqueConstraint(fields=["booking", "extra"], name="unique_booking_extra")]

    def __str__(self):
        return str(self.extra)


class EmailLog(models.Model):
    """One email, sent or not. See emails.py."""

    class Kind(models.TextChoices):
        RECEIVED = "received", "Customer: request received"
        CONFIRMED = "confirmed", "Customer: confirmed"
        DECLINED = "declined", "Customer: declined"
        CANCELLED = "cancelled", "Customer: cancelled"
        OWNER_NEW = "owner_new", "Owner: new booking"
        REMINDER = "reminder", "Owner: reminder"

    class Status(models.TextChoices):
        PENDING = "pending", "Not sent yet"
        SENT = "sent", "Sent"
        FAILED = "failed", "Failed"

    # A reminder is about several bookings, so it has none here.
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, null=True, related_name="emails")
    kind = models.CharField(max_length=10, choices=Kind)
    recipient = models.EmailField()
    status = models.CharField(max_length=10, choices=Status, default=Status.PENDING, db_index=True)
    error = models.TextField(blank=True)
    created_at = models.DateTimeField("created", auto_now_add=True)
    claimed_at = models.DateTimeField(null=True, editable=False)
    sent_at = models.DateTimeField("sent", null=True)

    class Meta:
        ordering = ["-id"]
        verbose_name = "email"

    def __str__(self):
        return self.get_kind_display()


class RequestCount(models.Model):
    """How many booking requests or wrong passwords came from one connection. See limits.py.

    Kept in the database, so a restart does not reset it and every process of the live server shares it.
    Holds a connection's network and a number only, never a name or a password.
    """

    key = models.CharField(max_length=100, unique=True)
    count = models.PositiveIntegerField(default=0)
    ends = models.FloatField(db_index=True, help_text="When the count starts again, in seconds since 1970.")

    def __str__(self):
        return self.key
