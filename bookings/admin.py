from django import forms
from django.contrib import admin, messages
from django.db.models import Count
from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone
from django.utils.html import format_html, format_html_join

from office.admin_site import OfficeModelAdmin

from .availability import FULL, OPEN, TOO_LATE, Calendar
from .emails import KIND_FOR_STATUS, address_for, is_outdated, queue_status_email, send_emails
from .models import (
    Booking,
    BookingExtra,
    BusinessSettings,
    Customer,
    DayOff,
    EmailLog,
    Extra,
    Frequency,
    Service,
    Suburb,
    TimeSlot,
)
from .pricing import office_price, work_out_price
from .services import ALREADY_BOOKED, BookingProblem, change_status


@admin.register(Service)
class ServiceAdmin(OfficeModelAdmin):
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
class ExtraAdmin(OfficeModelAdmin):
    list_display = ["name", "price", "per_bedroom", "active"]
    list_editable = ["price", "active"]
    list_filter = ["active"]
    search_fields = ["name"]


@admin.register(Frequency)
class FrequencyAdmin(OfficeModelAdmin):
    list_display = ["name", "discount_percent", "active"]
    list_editable = ["discount_percent", "active"]
    list_filter = ["active"]
    search_fields = ["name"]


@admin.register(Suburb)
class SuburbAdmin(OfficeModelAdmin):
    list_display = ["name", "active"]
    list_editable = ["active"]
    list_filter = ["active"]
    search_fields = ["name"]
    filter_horizontal = ["nearby"]

    # The slug is the address of the suburb's page, so it is fixed once saved.
    def get_readonly_fields(self, request, obj=None):
        return ["slug"] if obj else []

    def get_prepopulated_fields(self, request, obj=None):
        return {} if obj else {"slug": ["name"]}


@admin.register(TimeSlot)
class TimeSlotAdmin(OfficeModelAdmin):
    list_display = ["__str__", "start_time", "end_time", "active"]
    list_editable = ["active"]
    list_filter = ["active"]


@admin.register(DayOff)
class DayOffAdmin(OfficeModelAdmin):
    list_display = ["date", "reason"]
    list_filter = ["date"]
    search_fields = ["reason"]


@admin.register(BusinessSettings)
class BusinessSettingsAdmin(OfficeModelAdmin):
    fieldsets = [
        ("Bookings", {"fields": ["teams", "auto_confirm", "booking_days_ahead"]}),
        ("Contact details", {"fields": ["phone", "whatsapp_number", "email", "instagram", "hours"]}),
        ("Terms", {"fields": ["legal_name", "abn", "late_fee", "no_access_fee"]}),
        ("Emails to you", {"fields": ["alert_email"]}),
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
class CustomerAdmin(OfficeModelAdmin):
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
        FULL: "This time is already booked, or the window is switched off.",
        TOO_LATE: "This job needs more windows than are left in the day. Choose an earlier start.",
    }

    def clean(self):
        data = super().clean()
        service, day, slot, status = (data.get(name) for name in ["service", "date", "slot", "status"])
        if status == Booking.Status.DONE and day and day > timezone.localdate():
            self.add_error("status", "This job is still to come. Mark it as done on the day.")
            return data
        if not (service and day and slot and status) or status in Booking.FREES_PLACE:
            return data
        before = self.initial.get("status") if self.instance.pk else None
        moved = before in [None, *Booking.FREES_PLACE] or bool(self.PLACE_FIELDS & set(self.changed_data))
        takes_place = status in Booking.HOLDS_PLACE and before not in Booking.HOLDS_PLACE
        if not moved and not takes_place:
            return data
        BusinessSettings.lock()
        calendar = Calendar(day, day, ignore_booking=self.instance.pk)
        if not moved:
            if calendar.is_booked(day, slot):
                self.add_error("status", ALREADY_BOOKED)
        elif day in calendar.days_off:
            self.add_error("date", "This is a day off. Remove it from Days off first if you want to work.")
        elif (state := calendar.status(day, slot, service)) != OPEN:
            self.add_error("slot", self.PROBLEMS[state])
        return data


@admin.register(Booking)
class BookingAdmin(OfficeModelAdmin):
    form = BookingAdminForm
    list_display = ["number", "status_label", "date", "slot", "customer", "service", "suburb", "total", "customer_type"]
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
    readonly_fields = ["number", "customer_type", "customer_says", "accepted_terms", "price_lines", "email_lines", "created_at", "updated_at"]
    inlines = [BookingExtraInline]
    actions = ["confirm_bookings", "decline_bookings"]
    fieldsets = [
        (None, {"fields": ["number", "status", "customer", "customer_type", "customer_says", "accepted_terms", "contact_email"]}),
        ("Job", {"fields": ["service", "bedrooms", "bathrooms", "frequency"]}),
        ("When and where", {"fields": ["date", "slot", "suburb", "street_address"]}),
        ("Price", {"fields": ["price_lines", "total"]}),
        ("Office", {"fields": ["staff_notes", "email_lines", "created_at", "updated_at"]}),
    ]

    def get_queryset(self, request):
        return super().get_queryset(request).with_returning()

    @admin.display(description="status", ordering="status")
    def status_label(self, booking):
        return format_html('<span class="tag {}">{}</span>', booking.status, booking.get_status_display())

    @admin.display(description="customer type")
    def customer_type(self, booking):
        if not booking.pk:
            return "-"
        return "Existing customer" if booking.returning else "New customer"

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        self._update_price(form)
        booking = form.instance
        if (not change or "status" in form.changed_data) and booking.status in KIND_FOR_STATUS:
            if not queue_status_email(booking):
                self._warn_no_address(request, booking)

    def _warn_no_address(self, request, booking):
        self.message_user(
            request, f"{booking} has no email address, so the customer was not emailed.", messages.WARNING
        )

    def changelist_view(self, request, extra_context=None):
        failed = EmailLog.objects.filter(status=EmailLog.Status.FAILED).count()
        if failed and request.method == "GET":
            url = reverse("admin:bookings_emaillog_changelist") + "?status__exact=failed"
            text = format_html('Emails that were not sent: {}. <a href="{}">See them and send again</a>', failed, url)
            self.message_user(request, text, messages.WARNING)
        return super().changelist_view(request, extra_context)

    def _update_price(self, form):
        """Work out the price once the extras are saved, when the total was left empty."""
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
            booking.price_breakdown = office_price(booking.total)
        else:
            return
        booking.save(update_fields=["price_breakdown", "total", "updated_at"])

    @admin.display(description="price breakdown")
    def price_lines(self, booking):
        lines = [(line["label"], line["amount"]) for line in booking.price_breakdown]
        return format_html_join("", "<div>{}: ${}</div>", lines) or "-"

    @admin.display(description="emails")
    def email_lines(self, booking):
        if not booking.pk:
            return "-"
        lines = [(log.get_kind_display(), log.recipient, log.get_status_display()) for log in booking.emails.all()]
        return format_html_join("", "<div>{} ({}): {}</div>", lines) or "-"

    @admin.action(description="Confirm selected bookings", permissions=["change"])
    def confirm_bookings(self, request, queryset):
        self._answer(request, queryset, Booking.Status.CONFIRMED)

    @admin.action(description="Decline selected bookings", permissions=["change"])
    def decline_bookings(self, request, queryset):
        self._answer(request, queryset, Booking.Status.DECLINED)

    def _answer(self, request, queryset, status):
        """Answer the New bookings only, so a finished or cancelled job is never reopened by mistake."""
        selected = queryset.count()
        answered = []
        for booking in queryset:
            try:
                answered.append(change_status(booking.pk, status))
            except BookingProblem:
                self.message_user(request, f"{booking.number} was not confirmed: {ALREADY_BOOKED}", messages.ERROR)
                selected -= 1
        waiting = [booking for booking in answered if booking]
        for booking in waiting:
            self.log_change(request, booking, f"Status changed to {status.label}.")
            if not address_for(KIND_FOR_STATUS[status], booking):
                self._warn_no_address(request, booking)
        if waiting:
            self.message_user(request, f"{status.label}: {len(waiting)} booking(s).", messages.SUCCESS)
        if selected > len(waiting):
            self.message_user(
                request, f"Skipped {selected - len(waiting)} that were not New.", messages.WARNING
            )


@admin.register(EmailLog)
class EmailLogAdmin(OfficeModelAdmin):
    list_display = ["kind", "booking", "recipient", "status", "created_at", "sent_at"]
    list_filter = ["status", "kind"]
    list_select_related = ["booking"]
    search_fields = ["booking__number", "recipient"]
    readonly_fields = ["booking", "kind", "recipient", "status", "error", "created_at", "sent_at"]
    actions = ["send_again"]

    def has_add_permission(self, request):
        return False

    @admin.action(description="Send selected emails again", permissions=["change"])
    def send_again(self, request, queryset):
        """Try the unsent ones again, to the address the booking has now."""
        logs = list(queryset.exclude(status=EmailLog.Status.SENT).select_related("booking__customer"))
        outdated = [log for log in logs if is_outdated(log)]
        current = [log for log in logs if log not in outdated]
        for log in current:
            log.recipient = address_for(log.kind, log.booking) or log.recipient
            log.save(update_fields=["recipient"])
        pks = [log.pk for log in current]
        send_emails(pks)
        sent = EmailLog.objects.filter(pk__in=pks, status=EmailLog.Status.SENT).count()
        if sent:
            self.message_user(request, f"Sent: {sent}.", messages.SUCCESS)
        if len(pks) > sent:
            self.message_user(request, f"Not sent: {len(pks) - sent}. Open one to see why.", messages.ERROR)
        if outdated:
            text = f"Skipped {len(outdated)} that no longer match the booking's status."
            self.message_user(request, text, messages.WARNING)
        if not logs:
            self.message_user(request, "These emails were already sent.", messages.INFO)
