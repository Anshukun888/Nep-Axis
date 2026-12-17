from django import template

register = template.Library()


@register.filter
def whatsapp(business, message):
    """{{ business|whatsapp:"Hi Nep-Axis" }} gives a link that opens WhatsApp with the message typed in."""
    return business.whatsapp_url(message)


@register.filter
def dollars(amount):
    """1250.00 becomes $1,250 and -76.50 becomes −$76.50, as in the calculator."""
    value = float(amount)
    text = f"{abs(value):,.2f}".removesuffix(".00")
    return f"{'−' if value < 0 else ''}${text}"
