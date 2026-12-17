"""The owner can type a username, @username or the whole link. They all give the same link."""

import re

from django.core.exceptions import ValidationError

PATTERN = re.compile(r"(?:(?:https?://)?(?:www\.)?instagram\.com/|@)?([A-Za-z0-9._]{1,30})/?(?:\?.*)?")


def username(value):
    match = PATTERN.fullmatch((value or "").strip())
    return match[1] if match else ""


def validate_instagram(value):
    # "instagram.com" alone also looks like a username.
    if username(value).lower() in {"", "instagram.com", "www.instagram.com"}:
        raise ValidationError("Enter your Instagram username, for example nepaxis.cleaning.")


def instagram_link(value):
    name = username(value)
    return f"https://www.instagram.com/{name}/" if name else ""
