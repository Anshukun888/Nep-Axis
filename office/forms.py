from django import forms
from django.conf import settings
from django.contrib.admin.forms import AdminAuthenticationForm

from bookings.forms import BookingForm
from bookings.limits import count, take_back, visitor_address
from bookings.models import Booking, Extra, Frequency, Service


class LimitedLoginForm(AdminAuthenticationForm):
    """Both login pages use this form, so they share one limit on wrong passwords."""

    def clean(self):
        if not (self.cleaned_data.get("username") and self.cleaned_data.get("password")):
            return super().clean()
        # Count the try before checking it, so many tries at the same moment cannot pass the limit.
        key = f"wrong-passwords:{visitor_address(self.request)}"
        if count(key, settings.WRONG_PASSWORD_WAIT) > settings.WRONG_PASSWORDS_ALLOWED:
            minutes = settings.WRONG_PASSWORD_WAIT // 60
            raise forms.ValidationError(
                f"Too many wrong passwords from this connection. Please try again in {minutes} minutes."
            )
        data = super().clean()
        take_back(key)  # The password was right, so this try does not count.
        return data


class StaffBookingForm(BookingForm):
    """A phone booking. The same rules as the public form, with a few more things staff can fill in."""

    service = forms.ModelChoiceField(Service.objects.none(), to_field_name="slug", empty_label=None)
    bedrooms = forms.IntegerField(min_value=0, max_value=20, initial=2)
    bathrooms = forms.IntegerField(min_value=0, max_value=20, initial=1)
    frequency = forms.ModelChoiceField(
        Frequency.objects.none(), label="How often (house cleaning only)", required=False, empty_label=None
    )
    extras = forms.ModelMultipleChoiceField(
        Extra.objects.none(), required=False, widget=forms.CheckboxSelectMultiple
    )
    email = forms.EmailField(label="Email (optional)", required=False)
    street_address = forms.CharField(label="Street address (optional)", max_length=200, required=False)
    total = forms.DecimalField(
        label="Price in dollars (leave empty to work it out)",
        min_value=0,
        max_digits=8,
        decimal_places=2,
        required=False,
    )
    staff_notes = forms.CharField(
        label="Staff notes (optional)", required=False, widget=forms.Textarea({"rows": 3})
    )
    confirmed = forms.BooleanField(label="Confirm this booking now", required=False, initial=True)
    customer_says = None  # Staff see the customer type themselves.
    accept_terms = None  # Only the customer can accept the terms.
    form_key = None
    website = None  # The spam trap is for the public form.

    field_order = [
        "name",
        "phone",
        "email",
        "service",
        "bedrooms",
        "bathrooms",
        "frequency",
        "extras",
        "date",
        "slot",
        "suburb",
        "street_address",
        "total",
        "staff_notes",
        "confirmed",
    ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Staff can also book commercial jobs, which have no online price.
        self.fields["service"].queryset = Service.objects.filter(active=True)
        self.fields["extras"].queryset = Extra.objects.filter(active=True)
        # The customer's details are not the ones saved in the staff member's browser.
        for name in ["name", "phone", "email"]:
            self.fields[name].widget.attrs["autocomplete"] = "off"

    def clean(self):
        data = super().clean()
        service = data.get("service")
        if service and not service.has_online_price:
            data["bedrooms"] = data["bathrooms"] = 0
        return data


class StaffDetailsForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ["street_address", "staff_notes"]
        widgets = {"staff_notes": forms.Textarea({"rows": 5})}
        help_texts = {"street_address": ""}
