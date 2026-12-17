from django import forms
from django.contrib import admin, messages
from django.db.models import Count, Exists, OuterRef
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.html import format_html_join

from .availability import FULL, OPEN, TOO_LATE, Calendar
from .models import (
    Booking,
    BookingExtra,
    BusinessSettings,
    Customer,
    DayOff,
    Extra,
    Frequency,
    Service,
    Suburb,
    TimeSlot,
)
from .pricing import work_out_price

admin.site.site_header = "Nep-Axis office"
admin.site.site_title = "Nep-Axis office"
admin.site.index_title = "Bookings and settings"


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = [
        "name",
        "base_price",
        "price_per_bedroom",
        "price_per_bathroom",
        "slots_needed",
        "can_auto_confirm",
        "has_online_price",
        "active",
        "order",
    ]
    list_editable = ["active", "order"]
    list_filter = ["active", "has_online_price"]
    search_fields = ["name", "description"]

    # The slug is part of web addresses and booking rules, so it is fixed once saved.
    def get_readonly_fields(self, request, obj=None):
        return ["slug"] if obj else []

    def get_prepopulated_fields(self, request, obj=None):
        return {} if obj else {"slug": ["name"]}


@admin.register(Extra)
class ExtraAdmin(admin.ModelAdmin):
    list_display = ["name", "price", "per_bedroom", "active"]
    list_editable = ["price", "active"]
    list_filter = ["active"]
    search_fields = ["name"]


@admin.register(Frequency)
class FrequencyAdmin(admin.ModelAdmin):
    list_display = ["name", "discount_percent", "active"]
    list_editable = ["discount_percent", "active"]
    list_filter = ["active"]
    search_fields = ["name"]


@admin.register(Suburb)
class SuburbAdmin(admin.ModelAdmin):
    list_display = ["name", "active"]
    list_editable = ["active"]
    list_filter = ["active"]
    search_fields = ["name"]
    prepopulated_fields = {"slug": ["name"]}


@admin.register(TimeSlot)
class TimeSlotAdmin(admin.ModelAdmin):
    list_display = ["__str__", "start_time", "end_time", "active"]
    list_editable = ["active"]
    list_filter = ["active"]


@admin.register(DayOff)
class DayOffAdmin(admin.ModelAdmin):
    list_display = ["date", "reason"]
    list_filter = ["date"]
    search_fields = ["reason"]


@admin.register(BusinessSettings)
class BusinessSettingsAdmin(admin.ModelAdmin):
    fieldsets = [
        ("Bookings", {"fields": ["teams", "auto_confirm", "booking_days_ahead"]}),
        ("Contact details", {"fields": ["phone", "whatsapp_number", "email", "abn", "hours"]}),
    ]

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    # There is only one row, so open it instead of showing a list.
    def changelist_view(self, request, extra_context=None):
        settings_row = BusinessSettings.load()
        return redirect(reverse("admin:bookings_businesssettings_change", args=[settings_row.pk]))


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ["name", "phone", "email", "booking_count"]
    search_fields = ["name", "phone", "phone_normalised", "email"]
    readonly_fields = ["phone_normalised"]

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(booking_total=Count("bookings"))

    @admin.display(description="bookings", ordering="booking_total")
    def booking_count(self, customer):
        return customer.booking_total


class BookingExtraInline(admin.TabularInline):
    model = BookingExtra
    extra = 0


class BookingAdminForm(forms.ModelForm):
    """Staff may book any date, such as today, but only where a team is free."""

    PLACE_FIELDS = {"service", "date", "slot"}
    PROBLEMS = {
        FULL: "All teams are busy at this time, or the window is switched off.",
        TOO_LATE: "This job needs more windows than are left in the day. Choose an earlier start.",
    }

    def clean(self):
        data = super().clean()
        service, day, slot, status = (data.get(name) for name in ["service", "date", "slot", "status"])
        if not (service and day and slot and status) or status in Booking.FREES_PLACE:
            return data
        held_before = self.instance.pk and self.initial.get("status") not in Booking.FREES_PLACE
        if held_before and not self.PLACE_FIELDS & set(self.changed_data):
            return data
        BusinessSettings.lock()
        calendar = Calendar(day, day, ignore_booking=self.instance.pk)
        if day in calendar.days_off:
            self.add_error("date", "This is a day off. Remove it from Days off first if you want to work.")
        elif (state := calendar.status(day, slot, service)) != OPEN:
            self.add_error("slot", self.PROBLEMS[state])
        return data


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    form = BookingAdminForm
    list_display = ["number", "customer", "customer_type", "service", "suburb", "date", "slot", "total", "status"]
    list_filter = ["status", "service", "date"]
    list_select_related = ["customer", "service", "slot"]
    date_hierarchy = "date"
    search_fields = [
        "number",
        "customer__name",
        "customer__phone",
        "customer__phone_normalised",
        "customer__email",
        "suburb",
    ]
    autocomplete_fields = ["customer"]
    readonly_fields = ["number", "customer_type", "price_lines", "created_at", "updated_at"]
    inlines = [BookingExtraInline]
    actions = ["confirm_bookings", "decline_bookings"]
    fieldsets = [
        (None, {"fields": ["number", "status", "customer", "customer_type"]}),
        ("Job", {"fields": ["service", "bedrooms", "bathrooms", "frequency"]}),
        ("When and where", {"fields": ["date", "slot", "suburb", "street_address"]}),
        ("Price", {"fields": ["price_lines", "total"]}),
        ("Office", {"fields": ["staff_notes", "created_at", "updated_at"]}),
    ]

    def get_queryset(self, request):
        earlier = Booking.objects.filter(customer=OuterRef("customer"), pk__lt=OuterRef("pk"))
        return super().get_queryset(request).annotate(returning=Exists(earlier))

    @admin.display(description="customer type")
    def customer_type(self, booking):
        if not booking.pk:
            return "-"
        return "Existing customer" if booking.returning else "New customer"

    def save_related(self, request, form, formsets, change):
        """Work out the price once the extras are saved, when the total was left empty."""
        super().save_related(request, form, formsets, change)
        booking = form.instance
        if booking.total is None:
            if not booking.service.has_online_price:
                return
            booking.price_breakdown, booking.total = work_out_price(
                booking.service,
                booking.bedrooms,
                booking.bathrooms,
                booking.extras.order_by("pk"),
                booking.frequency,
            )
        elif "total" in form.changed_data:
            booking.price_breakdown = [{"label": "Price set by the office", "amount": str(booking.total)}]
        else:
            return
        booking.save(update_fields=["price_breakdown", "total", "updated_at"])

    @admin.display(description="price breakdown")
    def price_lines(self, booking):
        lines = [(line["label"], line["amount"]) for line in booking.price_breakdown]
        return format_html_join("", "<div>{}: ${}</div>", lines) or "-"

    @admin.action(description="Confirm selected bookings", permissions=["change"])
    def confirm_bookings(self, request, queryset):
        self._answer(request, queryset, Booking.Status.CONFIRMED)

    @admin.action(description="Decline selected bookings", permissions=["change"])
    def decline_bookings(self, request, queryset):
        self._answer(request, queryset, Booking.Status.DECLINED)

    def _answer(self, request, queryset, status):
        """Answer the New bookings only, so a finished or cancelled job is never reopened by mistake."""
        selected = queryset.count()
        waiting = list(queryset.filter(status=Booking.Status.NEW))
        for booking in waiting:
            booking.status = status
            booking.save(update_fields=["status", "updated_at"])
            self.log_change(request, booking, f"Status changed to {status.label}.")
        if waiting:
            self.message_user(request, f"{status.label}: {len(waiting)} booking(s).", messages.SUCCESS)
        if selected > len(waiting):
            self.message_user(
                request, f"Skipped {selected - len(waiting)} that were not New.", messages.WARNING
            )
