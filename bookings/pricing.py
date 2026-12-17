"""Works out the price of a job. static/js/booking.js shows the same sums while the visitor taps."""

from decimal import ROUND_HALF_UP, Decimal

from .models import HOUSE_CLEANING_SLUG


def count(number, word):
    return f"{number} {word}{'' if number == 1 else 's'}"


def office_price(total):
    """The breakdown when staff type the price themselves."""
    return [{"label": "Price set by the office", "amount": str(total)}]


def work_out_price(service, bedrooms, bathrooms, extras=(), frequency=None):
    """Return (breakdown, total). The breakdown is stored on the booking as it is."""
    lines = [
        (f"{service.name}, base", service.base_price),
        (count(bedrooms, "bedroom"), service.price_per_bedroom * bedrooms),
        (count(bathrooms, "bathroom"), service.price_per_bathroom * bathrooms),
    ]
    for extra in extras:
        # A studio has no bedrooms but still has windows, so it counts as one.
        lines.append((extra.name, extra.price * (max(1, bedrooms) if extra.per_bedroom else 1)))
    total = sum((amount for _, amount in lines), Decimal(0))

    if frequency and frequency.discount_percent and service.slug == HOUSE_CLEANING_SLUG:
        percent = frequency.discount_percent
        # Discounts are whole dollars, as in the calculator.
        discount = (total * percent / 100).quantize(Decimal(1), rounding=ROUND_HALF_UP)
        lines.append((f"{frequency.name}, {percent.normalize():f}% off", -discount))
        total -= discount

    cents = Decimal("0.01")
    breakdown = [{"label": label, "amount": str(amount.quantize(cents))} for label, amount in lines]
    return breakdown, total.quantize(cents)
