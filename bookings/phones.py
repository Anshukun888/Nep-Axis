"""Australian phone numbers in one standard form, so the same number always matches."""

import re
from urllib.parse import quote

from django.core.exceptions import ValidationError


def normalise_phone(value):
    """Return +61... for Australian numbers, +... for overseas ones, or "" if there are no digits."""
    text = (value or "").strip()
    digits = re.sub(r"\D", "", text)
    if not digits:
        return ""
    international = text.lstrip("( ").startswith("+")
    for prefix in ("0011", "00"):
        if not international and digits.startswith(prefix):
            digits = digits[len(prefix) :]
            international = True
            break
    if international and not digits.startswith("61"):
        return "+" + digits
    if international or (digits.startswith("61") and len(digits) >= 11):
        digits = digits[2:]
    elif len(digits) == 8 and not digits.startswith("0"):
        digits = "3" + digits  # A landline typed without its area code. Melbourne is 03.
    return "+61" + digits.removeprefix("0")


def validate_phone(value):
    number = normalise_phone(value)
    if number.startswith("+61"):
        valid = len(number) == 12
    else:
        valid = 8 <= len(number) - 1 <= 15
    if not valid:
        raise ValidationError("Enter a full phone number, for example 0412 345 678.")


def call_link(phone):
    return f"tel:{normalise_phone(phone)}"


def whatsapp_link(phone, message):
    return f"https://wa.me/{normalise_phone(phone).removeprefix('+')}?text={quote(message)}"
