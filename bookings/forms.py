import re
import unicodedata
import uuid

from django import forms

from .availability import bookable_range, day_problem, next_open_day
from .models import Booking, BusinessSettings, Frequency, Service, TimeSlot
from .phones import validate_phone
from .suburb_list import tidy_suburb

# Letters, numbers, spaces, ' and -. A full stop only before a space or at the end, as in "St. Ives".
# So the box cannot carry a web or email address into the emails the website sends.
SUBURB_PATTERN = re.compile(r"[^\W_](?:[^\W_]|[ '’-]|\.(?= |$))*")
MAX_BEDROOMS = 6
MAX_BATHROOMS = 4
# The calculator sits in another part of the page. This ties its inputs to the booking form.
IN_CALCULATOR = {"form": "bf"}


def bookable_services():
    return Service.objects.filter(active=True, has_online_price=True)


class BookingForm(forms.Form):
    service = forms.ModelChoiceField(
        Service.objects.none(),
        to_field_name="slug",
        empty_label=None,
        widget=forms.RadioSelect(IN_CALCULATOR),
        error_messages={"required": "Choose a type of clean."},
    )
    bedrooms = forms.IntegerField(min_value=0, max_value=MAX_BEDROOMS, initial=2, widget=forms.HiddenInput)
    bathrooms = forms.IntegerField(min_value=1, max_value=MAX_BATHROOMS, initial=1, widget=forms.HiddenInput)
    frequency = forms.ModelChoiceField(
        Frequency.objects.none(), required=False, empty_label=None, widget=forms.RadioSelect(IN_CALCULATOR)
    )
    # Saved for staff only. The website never says whether it knows the customer.
    customer_says = forms.ChoiceField(
        label="Have you booked with us before?",
        choices=[("", "Choose an answer"), *Booking.CustomerSays.choices],
        error_messages={"required": "Tell us if you are a new customer."},
    )
    name = forms.CharField(
        label="Full name",
        max_length=150,
        widget=forms.TextInput({"autocomplete": "name"}),
        error_messages={"required": "Enter your name."},
    )
    phone = forms.CharField(
        max_length=30,
        validators=[validate_phone],
        widget=forms.TextInput({"type": "tel", "autocomplete": "tel"}),
        error_messages={"required": "Enter your phone number."},
    )
    email = forms.EmailField(
        widget=forms.EmailInput({"autocomplete": "email"}),
        error_messages={
            "required": "Enter your email address.",
            "invalid": "Enter a full email address, for example name@example.com.",
        },
    )
    suburb = forms.CharField(max_length=100, error_messages={"required": "Enter your suburb."})
    date = forms.DateField(
        label="Day",
        input_formats=["%Y-%m-%d"],
        widget=forms.DateInput({"type": "date"}, format="%Y-%m-%d"),
        error_messages={"required": "Choose a day.", "invalid": "Choose a day."},
    )
    slot = forms.ModelChoiceField(
        TimeSlot.objects.none(),
        label="Arrival window",
        empty_label=None,
        error_messages={"required": "Choose an arrival window.", "invalid_choice": "Choose an arrival window."},
    )
    accept_terms = forms.BooleanField(
        label="Terms and conditions",
        error_messages={"required": "Tick this box to accept the terms and conditions."},
    )
    # Becomes the address of the customer's private page. Each time the form opens it gets a new one.
    form_key = forms.UUIDField(required=False, initial=uuid.uuid4, widget=forms.HiddenInput)
    # A trap for spam programs. People cannot see it, so it must stay empty.
    website = forms.CharField(
        required=False, label="Leave this empty", widget=forms.TextInput({"autocomplete": "off", "tabindex": "-1"})
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.settings_row = BusinessSettings.load()
        services = bookable_services()
        self.fields["service"].queryset = services
        self.fields["frequency"].queryset = Frequency.objects.filter(active=True)
        self.fields["slot"].queryset = TimeSlot.objects.filter(active=True)

        first, last = bookable_range(self.settings_row)
        self.fields["date"].widget.attrs.update({"min": first.isoformat(), "max": last.isoformat()})
        if self.is_bound:
            return
        # Nothing is chosen for the customer, except by links such as /?service=house-cleaning.
        chosen = services.filter(slug=self.initial.get("service", "")).first()
        self.initial["service"] = chosen.slug if chosen else None
        service = chosen or services.first()
        if service:
            self.initial["date"] = self.initial.get("date") or next_open_day(service, self.settings_row) or first
        self.initial["frequency"] = self.fields["frequency"].queryset.first()

    def clean_name(self):
        name = self.cleaned_data["name"]
        if any(unicodedata.category(letter).startswith("C") for letter in name):
            raise forms.ValidationError("Enter your name on one line.")
        return name

    def clean_suburb(self):
        suburb = tidy_suburb(self.cleaned_data["suburb"])
        if not SUBURB_PATTERN.fullmatch(suburb):
            raise forms.ValidationError("Enter the name of your suburb only, for example Newtown.")
        return suburb

    def clean_date(self):
        day = self.cleaned_data["date"]
        problem = day_problem(day, self.settings_row)
        if problem:
            raise forms.ValidationError(problem)
        return day
