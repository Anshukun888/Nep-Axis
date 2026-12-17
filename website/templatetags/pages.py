import re

from django import template
from django.utils.html import format_html, format_html_join, linebreaks
from django.utils.safestring import mark_safe

register = template.Library()


@register.filter
def article(text):
    """Text from the admin as HTML: empty lines make paragraphs and "## Heading" makes a heading. All else is escaped."""
    parts = []
    for block in re.split(r"(?m)^(##[ \t]+.+)$", text.replace("\r\n", "\n")):
        if block.startswith("## "):
            parts.append(format_html("<h2>{}</h2>", block[3:].strip()))
        elif block.strip():
            parts.append(mark_safe(linebreaks(block.strip(), autoescape=True)))
    return format_html_join("\n", "{}", ((part,) for part in parts))


@register.filter
def points(text):
    """One point on each line, without the empty lines."""
    return [line.strip() for line in text.splitlines() if line.strip()]
